"""OctoPus Music Hunter — desktop entry point (pywebview + Edge WebView2)."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import threading
import traceback
import webbrowser
from pathlib import Path

import webview

from hunter import APP_NAME, APP_VERSION, net
from hunter import tags as T
from hunter.hunt import Hunter, build_proposal, local_proposal
from hunter.library import image_to_data_url, scan_album
from hunter.player import PLAYABLE, AudioServer
from hunter.sources import discogs, spotify

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
SETTINGS = net.app_dir() / "settings.json"
PLAYLISTS = net.app_dir() / "playlists"
PLAYLISTS.mkdir(exist_ok=True)


def load_settings() -> dict:
    try:
        return json.loads(SETTINGS.read_text("utf-8"))
    except Exception:
        return {"recent": [], "discogs_token": ""}


def save_settings(s: dict) -> None:
    try:
        SETTINGS.write_text(json.dumps(s, ensure_ascii=False, indent=2), "utf-8")
    except OSError:
        pass


class Api:
    def __init__(self):
        self._window = None
        self._album = None
        self._hunter = Hunter(self._emit)
        self._covers: dict[str, tuple[bytes, str]] = {}
        self._busy = threading.Lock()
        self.settings = load_settings()
        discogs.set_token(self.settings.get("discogs_token", ""))
        spotify.set_credentials(self.settings.get("spotify_id", ""), self.settings.get("spotify_secret", ""))
        self._audio = AudioServer()
        self._mini = None
        self._quitting = False

    # ---------------------------------------------------------------- plumbing
    def _emit(self, ev: dict) -> None:
        if self._window:
            try:
                self._window.evaluate_js(f"window.__hunterEvent && window.__hunterEvent({json.dumps(ev, ensure_ascii=False)})")
            except Exception:
                pass

    @staticmethod
    def _err(e: Exception) -> dict:
        traceback.print_exc()
        return {"ok": False, "error": f"{e.__class__.__name__}: {e}"}

    # ---------------------------------------------------------------- state
    def get_state(self):
        return {"ok": True, "app": APP_NAME, "version": APP_VERSION,
                "recent": self.settings.get("recent", [])[:8],
                "has_discogs_token": bool(self.settings.get("discogs_token")),
                "has_spotify": spotify.configured(),
                "audio_base": self._audio.base, "audio_token": self._audio.token,
                "playable": sorted(x.lstrip(".") for x in PLAYABLE),
                "queue": self.settings.get("queue", {"items": [], "index": -1}),
                "fields": T.FIELDS}

    # ---------------------------------------------------------------- streaming services
    def set_spotify(self, client_id: str, client_secret: str):
        spotify.set_credentials(client_id, client_secret)
        if client_id or client_secret:
            try:
                spotify.test()
            except Exception as e:
                spotify.set_credentials(self.settings.get("spotify_id", ""), self.settings.get("spotify_secret", ""))
                return {"ok": False, "error": str(e)}
        self.settings["spotify_id"] = (client_id or "").strip()
        self.settings["spotify_secret"] = (client_secret or "").strip()
        save_settings(self.settings)
        return {"ok": True, "configured": spotify.configured()}

    def hunt_service(self, service: str, opts=None):
        opts = opts or {}
        if not self._album:
            return {"ok": False, "error": "Load an album folder first."}
        if service == "spotify" and not spotify.configured():
            q = f"{opts.get('album') or self._album['summary']['query_album']} {opts.get('artist') or ''}".strip()
            return {"ok": False, "needs_setup": True, "search_url": spotify.search_url(q)}
        if not self._busy.acquire(blocking=False):
            return {"ok": False, "error": "A search is already running."}
        try:
            res = self._hunter.run_service(self._album, service, opts.get("album", ""), opts.get("artist", ""))
            return {"ok": True, **res}
        except PermissionError as e:
            return {"ok": False, "error": str(e), "needs_setup": service == "spotify"}
        except Exception as e:
            return self._err(e)
        finally:
            self._busy.release()

    # ---------------------------------------------------------------- player / playlists
    def save_queue(self, items, index):
        self.settings["queue"] = {"items": (items or [])[:5000], "index": index}
        save_settings(self.settings)
        return {"ok": True}

    def describe_paths(self, paths):
        """Tag info for paths (used when importing an .m3u8 or restoring a playlist)."""
        out = []
        for p in (paths or [])[:5000]:
            item = {"path": p, "exists": os.path.isfile(p)}
            if item["exists"]:
                r = T.read_tags(p)
                f = r["fields"]
                item.update(title=f["title"] or Path(p).stem, artist=f["artist"], album=f["album"],
                            length=(r["info"] or {}).get("length", 0))
            else:
                item.update(title=Path(p).stem, artist="", album="", length=0)
            out.append(item)
        return {"ok": True, "items": out}

    def check_paths(self, paths):
        return {"ok": True, "exists": [os.path.isfile(p) for p in (paths or [])]}

    @staticmethod
    def _pl_file(name: str) -> Path:
        safe = "".join(c for c in name if c not in '<>:"/\\|?*').strip()[:80] or "Playlist"
        return PLAYLISTS / f"{safe}.json"

    def list_playlists(self):
        out = []
        for p in sorted(PLAYLISTS.glob("*.json"), key=lambda p: -p.stat().st_mtime):
            try:
                d = json.loads(p.read_text("utf-8"))
                out.append({"name": d.get("name") or p.stem, "count": len(d.get("items", [])), "file": p.stem})
            except Exception:
                continue
        return {"ok": True, "playlists": out}

    def save_playlist(self, name: str, items):
        name = (name or "").strip() or "Playlist"
        f = self._pl_file(name)
        f.write_text(json.dumps({"name": name, "items": items or []}, ensure_ascii=False, indent=1), "utf-8")
        return {"ok": True, "name": name}

    def load_playlist(self, name: str):
        f = self._pl_file(name)
        if not f.exists():
            return {"ok": False, "error": "Playlist not found"}
        d = json.loads(f.read_text("utf-8"))
        items = d.get("items", [])
        ex = [os.path.isfile(i.get("path", "")) for i in items]
        for i, e in zip(items, ex):
            i["exists"] = e
        return {"ok": True, "name": d.get("name", name), "items": items}

    def delete_playlist(self, name: str):
        f = self._pl_file(name)
        if f.exists():
            f.unlink()
        return {"ok": True}

    def export_m3u(self, name: str, items):
        try:
            res = self._window.create_file_dialog(webview.FileDialog.SAVE, save_filename=f"{name or 'Playlist'}.m3u8",
                                                  file_types=("M3U8 playlist (*.m3u8)",))
        except Exception as e:
            return self._err(e)
        if not res:
            return {"ok": False, "cancelled": True}
        dest = res if isinstance(res, str) else res[0]
        lines = ["#EXTM3U"]
        for i in items or []:
            lines.append(f"#EXTINF:{int(i.get('length') or 0)},{i.get('artist', '')} - {i.get('title', '')}")
            lines.append(i["path"])
        Path(dest).write_text("\n".join(lines) + "\n", "utf-8")
        return {"ok": True, "path": dest}

    # ---------------------------------------------------------------- mini player
    # The mini window is a remote: audio stays in the (hidden) main window.
    MINI_W, MINI_H = 280, 400

    def open_mini(self):
        if self._mini:
            self._mini.show()
            return {"ok": True}
        pos = self.settings.get("mini_pos")
        try:
            scr = webview.screens[0]
            if not pos:
                pos = [scr.x + scr.width - self.MINI_W - 24, scr.y + scr.height - self.MINI_H - 64]
            # keep it fully on screen (e.g. after a resolution change)
            pos = [min(max(pos[0], scr.x), scr.x + scr.width - self.MINI_W),
                   min(max(pos[1], scr.y), scr.y + scr.height - self.MINI_H - 40)]
        except Exception:
            pos = pos or [None, None]
        on_top = self.settings.get("mini_on_top", True)
        self._mini = webview.create_window(
            "OctoPus Mini Player", url=str(BASE / "ui" / "mini.html"), js_api=self,
            width=self.MINI_W, height=self.MINI_H, x=pos[0], y=pos[1], resizable=False,
            frameless=True, easy_drag=False, shadow=False, on_top=on_top,
            background_color="#121315",
        )
        mini = self._mini

        def moved(x, y):
            self.settings["mini_pos"] = [int(x), int(y)]

        def closed():
            if self._mini is mini:
                self._mini = None
            save_settings(self.settings)
            if self._window and not self._quitting:
                self._window.show()

        def shown():
            _cut_out_background(mini)

        mini.events.moved += moved
        mini.events.closed += closed
        mini.events.shown += shown
        self._window.hide()
        return {"ok": True}

    def close_mini(self, expand=True):
        mini, self._mini = self._mini, None
        if self._window:
            self._window.show()
            self._window.evaluate_js("window.__miniClosed && window.__miniClosed()")
        if mini:
            save_settings(self.settings)
            mini.destroy()
        return {"ok": True}

    def mini_on_top(self, on: bool):
        self.settings["mini_on_top"] = bool(on)
        save_settings(self.settings)
        if self._mini:
            self._mini.on_top = bool(on)
        return {"ok": True, "on_top": bool(on)}

    def mini_ready(self):
        if self._window:
            self._window.evaluate_js("window.__miniPush && window.__miniPush(true)")
        return {"ok": True}

    def mini_cmd(self, cmd: str, arg=None):
        """Mini window → main window player."""
        if self._window:
            self._window.evaluate_js(f"window.__miniCmd && window.__miniCmd({json.dumps(cmd)}, {json.dumps(arg)})")
        return {"ok": True}

    def mini_push(self, state):
        """Main window player → mini window."""
        if self._mini:
            state["onTop"] = self.settings.get("mini_on_top", True)
            try:
                self._mini.evaluate_js(f"window.__miniState && window.__miniState({json.dumps(state, ensure_ascii=False)})")
            except Exception:
                pass
        return {"ok": True}

    def quit_app(self):
        self._quitting = True
        save_settings(self.settings)
        for w in list(webview.windows):
            try:
                w.destroy()
            except Exception:
                pass
        return {"ok": True}

    def import_m3u(self):
        try:
            res = self._window.create_file_dialog(webview.FileDialog.OPEN,
                                                  file_types=("Playlists (*.m3u8;*.m3u;*.json)", "All files (*.*)"))
        except Exception as e:
            return self._err(e)
        if not res:
            return {"ok": False, "cancelled": True}
        src = Path(res[0] if isinstance(res, (list, tuple)) else res)
        if src.suffix.lower() == ".json":
            d = json.loads(src.read_text("utf-8"))
            return {"ok": True, "name": d.get("name", src.stem), "items": d.get("items", [])}
        from hunter.library import read_text_file
        paths = []
        for line in read_text_file(src).splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            p = Path(line)
            if not p.is_absolute():
                p = (src.parent / p).resolve()
            paths.append(str(p))
        d = self.describe_paths(paths)
        return {"ok": True, "name": src.stem, "items": d["items"]}

    def set_discogs_token(self, tok: str):
        self.settings["discogs_token"] = (tok or "").strip()
        discogs.set_token(self.settings["discogs_token"])
        save_settings(self.settings)
        return {"ok": True}

    def forget_recent(self, path: str):
        self.settings["recent"] = [p for p in self.settings.get("recent", []) if p != path]
        save_settings(self.settings)
        return {"ok": True, "recent": self.settings["recent"][:8]}

    def clear_cache(self):
        return {"ok": True, "removed": net.clear_cache()}

    # ---------------------------------------------------------------- folder
    def pick_folder(self):
        start = self.settings.get("recent", [""])[0] if self.settings.get("recent") else ""
        try:
            res = self._window.create_file_dialog(webview.FileDialog.FOLDER,
                                                  directory=str(Path(start).parent) if start else "")
        except Exception:
            res = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        if not res:
            return {"ok": False, "cancelled": True}
        return {"ok": True, "path": res[0] if isinstance(res, (list, tuple)) else res}

    def load_album(self, path: str):
        try:
            path = (path or "").strip().strip('"')
            album = scan_album(path, progress=lambda d, t, f: self._emit(
                {"type": "scan", "done": d, "total": t, "file": f}))
            album["local_proposal"] = local_proposal(album)
            self._album = album
            self._hunter = Hunter(self._emit)
            self._covers.clear()
            rec = [path] + [p for p in self.settings.get("recent", []) if p.lower() != path.lower()]
            self.settings["recent"] = rec[:12]
            save_settings(self.settings)
            return {"ok": True, "album": album}
        except Exception as e:
            return self._err(e)

    def reveal(self, path: str):
        try:
            if os.path.isdir(path):
                os.startfile(path)
            else:
                subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
            return {"ok": True}
        except Exception as e:
            return self._err(e)

    def open_url(self, url: str):
        if url.startswith(("http://", "https://")):
            webbrowser.open(url)
        return {"ok": True}

    # ---------------------------------------------------------------- hunt
    def hunt(self, opts=None):
        opts = opts or {}
        if not self._album:
            return {"ok": False, "error": "Load an album folder first."}
        if not self._busy.acquire(blocking=False):
            return {"ok": False, "error": "A search is already running."}
        try:
            res = self._hunter.run(self._album, deep=bool(opts.get("deep")),
                                   query_album=opts.get("album", ""), query_artist=opts.get("artist", ""))
            return {"ok": True, **res}
        except Exception as e:
            return self._err(e)
        finally:
            self._busy.release()

    def select_candidate(self, cid: str):
        try:
            c = self._hunter.prepare(cid)
            prop = build_proposal(self._album, c)
            return {"ok": True, "candidate": Hunter.public(c), "proposal": prop}
        except Exception as e:
            return self._err(e)

    def candidate_cover(self, cid: str):
        try:
            c = self._hunter.candidates.get(cid)
            if not c or not c.get("cover_url"):
                return {"ok": False, "error": "No cover on this page."}
            if cid not in self._covers:
                data = net.fetch(c["cover_url"], binary=True, browser=True)
                self._covers[cid] = (data, _mime(data))
            data, _ = self._covers[cid]
            url, meta = image_to_data_url(data)
            return {"ok": True, "data_url": url, **meta, "url": c["cover_url"]}
        except Exception as e:
            return self._err(e)

    # ---------------------------------------------------------------- save
    def save(self, payload):
        """payload = {changes:[{path, fields:{f:v}}], cover:{cid, embed, file, filename}}"""
        if not self._album:
            return {"ok": False, "error": "No album loaded."}
        changes = payload.get("changes") or []
        cov = payload.get("cover") or {}
        cover_bytes = None
        if cov.get("cid") and (cov.get("embed") or cov.get("file")):
            got = self._covers.get(cov["cid"])
            if not got:
                r = self.candidate_cover(cov["cid"])
                if not r.get("ok"):
                    return r
                got = self._covers.get(cov["cid"])
            cover_bytes = _as_jpeg_or_png(*got)
        results = []
        known = {t["path"] for t in self._album["tracks"]}
        embed_paths = set(payload.get("embed_paths") or [])
        targets = {c["path"]: c.get("fields") or {} for c in changes if c.get("path") in known}
        if cover_bytes and cov.get("embed"):
            for p in embed_paths or known:
                if p in known:
                    targets.setdefault(p, {})
        total = len(targets)
        for i, (p, fields) in enumerate(targets.items(), 1):
            self._emit({"type": "save", "done": i - 1, "total": total, "file": Path(p).name})
            try:
                emb = cover_bytes if (cover_bytes and cov.get("embed") and (not embed_paths or p in embed_paths)) else None
                if not fields and not emb:
                    continue
                T.write_tags(p, fields, cover=emb)
                results.append({"path": p, "ok": True})
            except Exception as e:
                results.append({"path": p, "ok": False, "error": str(e)})
        if cover_bytes and cov.get("file"):
            name = (cov.get("filename") or "cover.jpg").strip() or "cover.jpg"
            ext = ".png" if cover_bytes[1] == "image/png" else ".jpg"
            name = Path(name).stem + ext
            dest = Path(self._album["folder"]) / name
            try:
                if dest.exists():
                    dest.replace(dest.with_name(f"{dest.stem} (old){dest.suffix}"))
                dest.write_bytes(cover_bytes[0])
                results.append({"path": str(dest), "ok": True, "cover_file": True})
            except OSError as e:
                results.append({"path": str(dest), "ok": False, "error": str(e)})
        self._emit({"type": "save", "done": total, "total": total, "file": ""})
        album = scan_album(self._album["folder"])
        album["local_proposal"] = local_proposal(album)
        self._album = album
        return {"ok": True, "results": results, "written": sum(1 for r in results if r["ok"]),
                "failed": [r for r in results if not r["ok"]], "album": album}


def _mime(data: bytes) -> str:
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    return "application/octet-stream"


def _as_jpeg_or_png(data: bytes, mime: str) -> tuple[bytes, str]:
    if mime in ("image/jpeg", "image/png"):
        return data, mime
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=94)
    return buf.getvalue(), "image/jpeg"


def _dark_titlebar(window) -> None:
    try:
        import ctypes
        hwnd = window.native.Handle.ToInt32()
        dwm = ctypes.windll.dwmapi
        on = ctypes.c_int(1)
        dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(on), ctypes.sizeof(on))
        color = ctypes.c_int(0x000D0C0B)  # COLORREF 0x00BBGGRR -> #0B0C0D
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(color), ctypes.sizeof(color))
    except Exception:
        pass


MINI_RADIUS = 34  # CSS px, matches .device border-radius in mini.css


def _cut_out_background(window) -> None:
    """Clip the frameless mini window to the device's rounded shape.

    A window region (SetWindowRgn) removes the corners entirely, so there is no frame
    around the device and clicks inside it still land on the app (a colour-key
    transparency would make the WebView click-through)."""
    try:
        import ctypes
        from ctypes import wintypes
        hwnd = window.native.Handle.ToInt32()
        user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
        rc = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rc))
        w, h = rc.right - rc.left, rc.bottom - rc.top
        try:
            scale = user32.GetDpiForWindow(hwnd) / 96
        except Exception:
            scale = 1.0
        d = int(round(MINI_RADIUS * 2 * scale))
        rgn = gdi32.CreateRoundRectRgn(0, 0, w + 1, h + 1, d, d)
        user32.SetWindowRgn(hwnd, rgn, True)
    except Exception:
        traceback.print_exc()


def _bind_drop(window, api: Api) -> None:
    try:
        from webview.dom import DOMEventHandler

        def on_drop(e):
            files = (e.get("dataTransfer") or {}).get("files") or []
            for f in files:
                p = f.get("pywebviewFullPath")
                if p:
                    folder = p if os.path.isdir(p) else os.path.dirname(p)
                    window.evaluate_js(f"window.__hunterDrop && window.__hunterDrop({json.dumps(folder)})")
                    break

        def noop(e):
            pass

        window.dom.document.events.dragover += DOMEventHandler(noop, True, True)
        window.dom.document.events.drop += DOMEventHandler(on_drop, True, True)
    except Exception:
        traceback.print_exc()


def main():
    # drag the frameless mini player only by its own background, never via buttons / sliders inside it
    webview.settings["DRAG_REGION_DIRECT_TARGET_ONLY"] = True
    api = Api()
    window = webview.create_window(
        APP_NAME, url=str(BASE / "ui" / "index.html"), js_api=api,
        width=1480, height=940, min_size=(1040, 680), background_color="#0B0C0D",
        text_select=True,
    )
    api._window = window

    def on_shown():
        _dark_titlebar(window)

    def on_loaded():
        _bind_drop(window, api)

    def on_closing():
        # closing the full window quits the app, mini player included
        api.quit_app()

    window.events.shown += on_shown
    window.events.loaded += on_loaded
    window.events.closed += on_closing
    start_folder = next((a for a in sys.argv[1:] if os.path.isdir(a)), None)
    if start_folder:
        def boot():
            window.evaluate_js(f"window.__hunterDrop && window.__hunterDrop({json.dumps(start_folder)})")
        window.events.loaded += boot
    icon = BASE / "assets" / "icon.ico"
    webview.start(http_server=True, private_mode=False, storage_path=str(net.app_dir() / "webview"),
                  icon=str(icon) if icon.exists() else None, debug=bool(os.environ.get("OBH_DEBUG")))


if __name__ == "__main__":
    main()
