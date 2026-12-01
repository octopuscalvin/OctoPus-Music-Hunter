"""Scan an album folder: tracks, tags, covers, side files, album summary."""
from __future__ import annotations

import base64
import io
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from . import tags as T
from .textutil import (disc_from_path, first_int, split_folder_name,
                       title_from_filename, track_from_filename)

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
TEXT_EXT = {".txt", ".nfo", ".cue", ".log", ".m3u", ".m3u8", ".md"}
COVER_NAMES = ["cover", "folder", "front", "jacket", "albumart", "album", "jk", "booklet"]


def read_text_file(p: Path, limit: int = 200_000) -> str:
    raw = p.read_bytes()[:limit]
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8", "replace")
    # UTF-16 without BOM: many NULs in odd positions
    if len(raw) > 8 and raw[1::2].count(0) > len(raw) // 4:
        return raw.decode("utf-16-le", "replace")
    for enc in ("utf-8", "cp932", "big5", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def image_to_data_url(data: bytes, max_side: int = 720) -> tuple[str, dict]:
    """Downscale for display; return data URL and original dimensions."""
    try:
        im = Image.open(io.BytesIO(data))
        w, h = im.size
        meta = {"width": w, "height": h, "bytes": len(data), "format": (im.format or "").upper()}
        if max(w, h) > max_side:
            im.thumbnail((max_side, max_side))
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=88)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(), meta
    except Exception:
        return "", {"bytes": len(data)}


def _cover_rank(p: Path, root: Path) -> tuple:
    stem = p.stem.lower()
    named = next((i for i, n in enumerate(COVER_NAMES) if stem.startswith(n)), 99)
    depth = len(p.relative_to(root).parts)
    try:
        size = p.stat().st_size
    except OSError:
        size = 0
    album_named = 0 if stem == root.name.lower().split("~~")[-1].strip() else 1
    return (depth, min(named, 50 if album_named else 0), -size)


def local_suggestions(track: dict, set_disc_count: int) -> dict:
    """Fill obvious gaps from the file / folder names: {field: value}."""
    f = track["fields"]
    p = Path(track["path"])
    out = {}
    from_name = title_from_filename(p.stem)
    cur = (f.get("title") or "").strip()
    if from_name:
        if not cur:
            out["title"] = from_name
        # ID3v1-style truncation (30 chars) or a cut-off title that the file name completes
        elif len(cur) >= 28 and len(from_name) > len(cur) and from_name.lower().startswith(cur.lower().rstrip()):
            out["title"] = from_name
    if not (f.get("tracknumber") or "").strip() and track.get("track"):
        out["tracknumber"] = str(track["track"])
    if not (f.get("discnumber") or "").strip() and track.get("disc") and set_disc_count > 1:
        out["discnumber"] = str(track["disc"])
    if not (f.get("album") or "").strip():
        parent = p.parent
        if disc_from_path([parent.name], ""):
            parent = parent.parent
        _, alb = split_folder_name(parent.name)
        if alb:
            out["album"] = alb
    return out


def scan_album(folder: str, progress=None) -> dict:
    root = Path(folder)
    if not root.is_dir():
        raise FileNotFoundError(f"Folder not found: {folder}")

    audio_files: list[Path] = []
    images: list[Path] = []
    texts: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort(key=str.lower)
        for fn in sorted(filenames, key=str.lower):
            p = Path(dirpath) / fn
            ext = p.suffix.lower()
            if ext in T.AUDIO_EXT:
                audio_files.append(p)
            elif ext in IMAGE_EXT:
                images.append(p)
            elif ext in TEXT_EXT:
                texts.append(p)

    def load(p: Path) -> dict:
        r = T.read_tags(p)
        rel = p.relative_to(root)
        parts = list(rel.parts[:-1])
        f = r["fields"]
        disc = first_int(f["discnumber"]) or disc_from_path(parts, p.stem)
        track = first_int(f["tracknumber"]) or track_from_filename(p.stem)
        try:
            size = p.stat().st_size
        except OSError:
            size = 0
        return {
            "path": str(p),
            "rel": str(rel).replace("\\", "/"),
            "group": "/".join(parts) or ".",
            "filename": p.name,
            "ext": p.suffix.lower().lstrip("."),
            "size": size,
            "kind": r["kind"],
            "writable": T.writable(r["kind"]),
            "fields": f,
            "info": r["info"],
            "has_cover": r["has_cover"],
            "disc": disc,
            "track": track,
            "guess_title": f["title"] or title_from_filename(p.stem),
        }

    total = len(audio_files)
    if progress:
        progress(0, total, "")
    tracks = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for i, t in enumerate(ex.map(load, audio_files), 1):
            tracks.append(t)
            if progress and (i % 8 == 0 or i == total):
                progress(i, total, t["filename"])

    # "Format set" = top-level subfolder a copy lives in (e.g. FLAC in Disc 1/2 vs MP3/...)
    for t in tracks:
        rel_parts = Path(t["rel"]).parts
        top = rel_parts[0] if len(rel_parts) > 1 else "."
        # Disc folders are part of the same set; a sibling like "MP3" is another set
        t["set"] = "." if disc_from_path([top], "") else top

    tracks.sort(key=lambda t: (t["set"] != ".", t["set"].lower(), t["disc"] or 0, t["track"] or 0, t["rel"].lower()))

    discs_per_set: dict[str, set] = {}
    for t in tracks:
        discs_per_set.setdefault(t["set"], set()).add(t["disc"] or 1)
    for t in tracks:
        t["suggest"] = local_suggestions(t, len(discs_per_set.get(t["set"], ()))) if t["writable"] else {}

    # ---- album summary (majority vote) ----
    def vote(field: str) -> str:
        c = Counter(t["fields"][field] for t in tracks if t["fields"][field])
        return c.most_common(1)[0][0] if c else ""

    folder_artist, folder_album = split_folder_name(root.name)
    summary = {f: vote(f) for f in ("album", "albumartist", "date", "genre", "catalog", "label", "composer")}
    summary["artist"] = vote("artist")
    summary["folder_artist"] = folder_artist
    summary["folder_album"] = folder_album
    summary["query_album"] = summary["album"] or folder_album
    generic = {"konami", "various", "various artists", "va", "bemani sound team", ""}
    aa = summary["albumartist"] if summary["albumartist"].lower() not in generic else ""
    top = Counter(t["fields"]["artist"] for t in tracks if t["fields"]["artist"]).most_common(1)
    dominant = top[0][0] if top and top[0][1] > len(tracks) / 2 else ""   # skip for Various Artists
    summary["query_artist"] = folder_artist or aa or dominant

    sets = Counter(t["set"] for t in tracks)
    discs = sorted({t["disc"] for t in tracks if t["disc"]})
    fmt = Counter(t["ext"].upper() for t in tracks)

    # ---- covers ----
    cover = None
    if images:
        best = sorted(images, key=lambda p: _cover_rank(p, root))[0]
        try:
            url, meta = image_to_data_url(best.read_bytes())
            cover = {"source": "file", "path": str(best), "name": best.name, "data_url": url, **meta}
        except OSError:
            cover = None
    if cover is None:
        for t in tracks:
            if t["has_cover"]:
                emb = T.read_embedded_cover(t["path"])
                if emb:
                    url, meta = image_to_data_url(emb[0])
                    cover = {"source": "embedded", "path": t["path"], "name": f"embedded in {t['filename']}",
                             "data_url": url, **meta}
                    break

    side = []
    for p in texts[:20]:
        try:
            side.append({"name": str(p.relative_to(root)).replace("\\", "/"), "text": read_text_file(p)[:20000]})
        except OSError:
            pass

    return {
        "folder": str(root),
        "name": root.name,
        "summary": summary,
        "tracks": tracks,
        "stats": {
            "tracks": len(tracks),
            "sets": dict(sets),
            "discs": discs,
            "formats": dict(fmt),
            "bytes": sum(t["size"] for t in tracks),
            "length": round(sum(t["info"].get("length", 0) or 0 for t in tracks), 1),
            "embedded_covers": sum(1 for t in tracks if t["has_cover"]),
        },
        "cover": cover,
        "images": [str(p.relative_to(root)).replace("\\", "/") for p in images],
        "side_files": side,
    }
