"""Result sheets: Excel export, and copying the found songs to another drive (never moves or deletes)."""
from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from .textutil import norm

INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def safe_name(s: str, limit: int = 120) -> str:
    s = INVALID.sub("_", (s or "").strip()).rstrip(". ")
    return s[:limit] or "_"


# ---------------------------------------------------------------- Excel

def export_xlsx(path: str, sheet_title: str, columns: list[tuple[str, str, int]], rows: list[dict],
                info: list[tuple[str, str]] | None = None) -> str:
    """columns = [(key, header, width)]."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = safe_name(sheet_title, 31).replace("[", "(").replace("]", ")") or "Songs"
    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="1D1E22")
    ws.append([h for _k, h, _w in columns])
    for c in ws[1]:
        c.font, c.fill = head_font, head_fill
        c.alignment = Alignment(vertical="center")
    for r in rows:
        ws.append([_cell(r.get(k)) for k, _h, _w in columns])
    for i, (_k, _h, w) in enumerate(columns, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    if info:
        meta = wb.create_sheet("About")
        for k, v in info:
            meta.append([k, v])
        meta.column_dimensions["A"].width = 18
        meta.column_dimensions["B"].width = 90
    wb.save(path)
    return path


def _cell(v):
    if v is None:
        return ""
    if isinstance(v, (int, float)):
        return v
    return str(v)


# ---------------------------------------------------------------- copy to another drive

def dedupe(rows: list[dict]) -> tuple[list[dict], int]:
    """One file per song: same normalised title and length within 2 s. Lossless first, then bitrate, then size."""
    groups: dict[str, list[list[dict]]] = {}
    for r in rows:
        key = norm(r.get("title")) or norm(Path(r["path"]).stem)
        clusters = groups.setdefault(key, [])
        for cl in clusters:
            if abs((cl[0].get("length") or 0) - (r.get("length") or 0)) <= 2:
                cl.append(r)
                break
        else:
            clusters.append([r])
    keep = []
    for clusters in groups.values():
        for cl in clusters:
            cl.sort(key=lambda r: (-(r.get("lossless") or 0), -(r.get("bitrate") or 0), -(r.get("size") or 0)))
            keep.append(cl[0])
    order = {id(r): i for i, r in enumerate(rows)}
    keep.sort(key=lambda r: order[id(r)])
    return keep, len(rows) - len(keep)


def plan_copy(rows: list[dict], dest: str, layout: str = "keep", group_key: str = "", do_dedupe: bool = True) -> dict:
    chosen, dropped = dedupe(rows) if do_dedupe else (list(rows), 0)
    dest_p = Path(dest)
    used: set[str] = set()
    items = []
    for r in chosen:
        src = Path(r["path"])
        if layout == "keep":
            root = Path(r.get("root") or src.anchor)
            try:
                rel = src.relative_to(root)
                rel = Path(root.name) / rel
            except ValueError:
                rel = Path(src.parent.name) / src.name
            target = dest_p / rel
        else:
            artist = r.get("artist") or r.get("albumartist") or ""
            base = safe_name(f"{artist} - {r.get('title') or src.stem}" if artist else (r.get("title") or src.stem))
            folder = dest_p
            if layout == "group" and group_key:
                folder = dest_p / safe_name(str(r.get(group_key) or "Other"), 80)
            target = folder / f"{base}{src.suffix.lower()}"
            n = 2
            while str(target).lower() in used:
                target = folder / f"{base} ({n}){src.suffix.lower()}"
                n += 1
        used.add(str(target).lower())
        exists = target.exists() and target.stat().st_size == r.get("size")
        items.append({"src": str(src), "dst": str(target), "size": r.get("size") or 0, "exists": exists,
                      "title": r.get("title"), "artist": r.get("artist"), "length": r.get("length") or 0})
    need = sum(i["size"] for i in items if not i["exists"])
    try:
        probe = dest_p
        while not probe.exists() and probe.parent != probe:
            probe = probe.parent
        free = shutil.disk_usage(str(probe)).free
    except OSError:
        free = -1
    return {"items": items, "files": len(items), "skipped_dupes": dropped,
            "already_there": sum(1 for i in items if i["exists"]), "bytes": need, "free": free,
            "fits": free < 0 or need < free - 50 * 1024 * 1024, "dest": str(dest_p)}


def run_copy(plan: dict, playlist_name: str, progress=lambda d, t, m: None, cancel=lambda: False) -> dict:
    copied = skipped = 0
    failed = []
    todo = plan["items"]
    for i, it in enumerate(todo, 1):
        if cancel():
            break
        progress(i - 1, len(todo), Path(it["src"]).name)
        if it["exists"]:
            skipped += 1
            continue
        try:
            os.makedirs(os.path.dirname(it["dst"]), exist_ok=True)
            tmp = it["dst"] + ".part"
            shutil.copy2(it["src"], tmp)
            os.replace(tmp, it["dst"])
            copied += 1
        except OSError as e:
            failed.append({"file": it["src"], "error": str(e)})
            try:
                os.remove(it["dst"] + ".part")
            except OSError:
                pass
    # playlist next to the copies, relative paths so it works wherever the drive is mounted
    m3u = Path(plan["dest"]) / f"{safe_name(playlist_name or 'Songs')}.m3u8"
    try:
        lines = ["#EXTM3U"]
        for it in todo:
            if Path(it["dst"]).exists():
                lines.append(f"#EXTINF:{int(it['length'])},{it.get('artist') or ''} - {it.get('title') or ''}")
                lines.append(os.path.relpath(it["dst"], m3u.parent))
        m3u.parent.mkdir(parents=True, exist_ok=True)
        m3u.write_text("\n".join(lines) + "\n", "utf-8")
    except OSError:
        m3u = None
    progress(len(todo), len(todo), "")
    return {"ok": True, "copied": copied, "skipped": skipped, "failed": failed, "cancelled": cancel(),
            "playlist": str(m3u) if m3u else ""}
