"""Local audio server for the built-in player.

Binds to 127.0.0.1 on a random port and requires a per-session token, so only this
app's window can read files through it. Serves audio with HTTP Range (seeking) and
cover thumbnails. AIFF/AIFC (not playable in browsers) is converted to WAV once and cached.
"""
from __future__ import annotations

import array
import hashlib
import io
import mimetypes
import os
import secrets
import struct
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import net

NATIVE = {".mp3": "audio/mpeg", ".flac": "audio/flac", ".m4a": "audio/mp4", ".mp4": "audio/mp4",
          ".aac": "audio/aac", ".ogg": "audio/ogg", ".oga": "audio/ogg", ".opus": "audio/ogg",
          ".wav": "audio/wav"}
CONVERT = {".aif", ".aiff"}
PLAYABLE = set(NATIVE) | CONVERT

WAV_DIR = net.app_dir() / "cache" / "wav"
WAV_DIR.mkdir(parents=True, exist_ok=True)
_conv_lock = threading.Lock()


# ---------------------------------------------------------------- AIFF -> WAV

def _ext80(b: bytes) -> float:
    exp = ((b[0] & 0x7F) << 8) | b[1]
    mant = int.from_bytes(b[2:10], "big")
    if exp == 0 and mant == 0:
        return 0.0
    return mant * 2.0 ** (exp - 16383 - 63)


def aiff_to_wav(src: Path) -> Path:
    st = src.stat()
    key = hashlib.sha1(f"{src}|{st.st_size}|{st.st_mtime_ns}".encode("utf-8")).hexdigest()
    out = WAV_DIR / f"{key}.wav"
    if out.exists():
        return out
    with _conv_lock:
        if out.exists():
            return out
        data = src.read_bytes()
        if data[:4] != b"FORM" or data[8:12] not in (b"AIFF", b"AIFC"):
            raise ValueError("Not an AIFF file")
        aifc = data[8:12] == b"AIFC"
        pos, end = 12, min(len(data), 8 + struct.unpack(">I", data[4:8])[0])
        ch = bits = 0
        rate = 0.0
        comp = b"NONE"
        pcm = b""
        while pos + 8 <= end:
            cid = data[pos:pos + 4]
            size = struct.unpack(">I", data[pos + 4:pos + 8])[0]
            body = data[pos + 8:pos + 8 + size]
            if cid == b"COMM":
                ch, _frames, bits = struct.unpack(">hIh", body[:8])
                rate = _ext80(body[8:18])
                if aifc and len(body) >= 22:
                    comp = body[18:22]
            elif cid == b"SSND":
                off = struct.unpack(">I", body[:4])[0]
                pcm = body[8 + off:]
            pos += 8 + size + (size & 1)
        if not ch or not bits or not pcm:
            raise ValueError("AIFF without audio data")
        if comp not in (b"NONE", b"twos", b"sowt", b"raw "):
            raise ValueError(f"Compressed AIFC ({comp.decode('latin-1')}) is not supported")
        width = (bits + 7) // 8
        pcm = pcm[: len(pcm) - len(pcm) % (width * ch)]
        little = comp == b"sowt"
        if width == 1:
            # AIFF 8-bit is signed, WAV 8-bit is unsigned
            pcm = bytes((b + 128) & 0xFF for b in pcm)
        elif not little:
            if width == 2:
                a = array.array("h"); a.frombytes(pcm); a.byteswap(); pcm = a.tobytes()
            elif width == 4:
                a = array.array("i"); a.frombytes(pcm); a.byteswap(); pcm = a.tobytes()
            elif width == 3:
                be = pcm
                le = bytearray(len(be))
                le[0::3] = be[2::3]; le[1::3] = be[1::3]; le[2::3] = be[0::3]
                pcm = bytes(le)
        if sys.byteorder == "big" and width in (2, 4):
            raise ValueError("Big-endian host not supported")
        r = int(round(rate))
        block = ch * width
        hdr = b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVE"
        hdr += b"fmt " + struct.pack("<IHHIIHH", 16, 1, ch, r, r * block, block, width * 8)
        hdr += b"data" + struct.pack("<I", len(pcm))
        tmp = out.with_suffix(".part")
        with open(tmp, "wb") as f:
            f.write(hdr); f.write(pcm)
        os.replace(tmp, out)
        _prune_cache()
        return out


def _prune_cache(limit_bytes: int = 3 * 1024 ** 3) -> None:
    files = sorted(WAV_DIR.glob("*.wav"), key=lambda p: p.stat().st_atime)
    total = sum(p.stat().st_size for p in files)
    while files and total > limit_bytes:
        p = files.pop(0)
        total -= p.stat().st_size
        try:
            p.unlink()
        except OSError:
            pass


# ---------------------------------------------------------------- cover thumbnails

def cover_jpeg(path: Path, size: int = 320) -> bytes | None:
    from PIL import Image

    from . import tags as T
    from .library import COVER_NAMES, IMAGE_EXT
    data = None
    emb = T.read_embedded_cover(path)
    if emb:
        data = emb[0]
    else:
        for folder in (path.parent, path.parent.parent):
            imgs = [p for p in folder.glob("*") if p.suffix.lower() in IMAGE_EXT]
            imgs.sort(key=lambda p: (0 if any(p.stem.lower().startswith(n) for n in COVER_NAMES) else 1, -p.stat().st_size))
            if imgs:
                data = imgs[0].read_bytes()
                break
    if not data:
        return None
    try:
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.thumbnail((size, size))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=86)
        return buf.getvalue()
    except Exception:
        return None


# ---------------------------------------------------------------- server

class _Handler(BaseHTTPRequestHandler):
    server_version = "OctoPusPlayer/1"
    token = ""

    def log_message(self, *a):  # quiet
        pass

    def _fail(self, code: int, msg: str = ""):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(msg.encode("utf-8"))

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if not secrets.compare_digest(q.get("t", [""])[0], self.token):
            return self._fail(403, "bad token")
        p = Path(q.get("p", [""])[0])
        if not p.is_file():
            return self._fail(404, "missing file")
        ext = p.suffix.lower()
        if u.path == "/art":
            if ext not in PLAYABLE and ext not in {".ape", ".wv", ".wma", ".dsf", ".tta"}:
                return self._fail(403)
            img = cover_jpeg(p)
            if not img:
                return self._fail(404, "no cover")
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(img)))
            self.send_header("Cache-Control", "max-age=3600")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(img)
            return
        if u.path != "/audio" or ext not in PLAYABLE:
            return self._fail(415, "not playable")
        try:
            src = aiff_to_wav(p) if ext in CONVERT else p
        except Exception as e:
            return self._fail(415, str(e))
        ctype = "audio/wav" if ext in CONVERT else NATIVE.get(ext) or mimetypes.guess_type(str(p))[0] or "application/octet-stream"
        size = src.stat().st_size
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        status = 200
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].split(",")[0].partition("-")
            try:
                if a:
                    start = int(a)
                    end = int(b) if b else size - 1
                else:
                    start = max(0, size - int(b))
                end = min(end, size - 1)
                if start > end:
                    raise ValueError
                status = 206
            except ValueError:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Access-Control-Allow-Origin", "*")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with open(src, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(256 * 1024, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # player seeked / stopped


class AudioServer:
    def __init__(self):
        self.token = secrets.token_urlsafe(24)
        handler = type("H", (_Handler,), {"token": self.token})
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self.port}"
