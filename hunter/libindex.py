"""Whole-library index: one SQLite row per audio file, refreshed incrementally.

Only reads files. A rescan re-reads tags just for files whose size or mtime changed,
and drops rows for files that no longer exist under the scanned roots.
"""
from __future__ import annotations

import os
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import net
from . import tags as T
from .textutil import title_from_filename

DB_PATH = net.app_dir() / "library.db"
LOSSLESS = {"flac", "wav", "aif", "aiff", "ape", "wv", "tta", "dsf"}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tracks (
  path TEXT PRIMARY KEY, root TEXT, folder TEXT, filename TEXT, ext TEXT,
  size INTEGER, mtime REAL,
  title TEXT, artist TEXT, albumartist TEXT, album TEXT, composer TEXT, genre TEXT,
  tracknumber TEXT, discnumber TEXT, date TEXT, length REAL, bitrate INTEGER, lossless INTEGER
);
CREATE INDEX IF NOT EXISTS ix_root ON tracks(root);
"""
_lock = threading.Lock()


def connect() -> sqlite3.Connection:
    con = sqlite3.connect(str(DB_PATH), timeout=30, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.executescript(_SCHEMA)
    return con


def _read(path: str, root: str, size: int, mtime: float) -> tuple:
    p = Path(path)
    r = T.read_tags(path)
    f, info = r["fields"], r["info"] or {}
    ext = p.suffix.lower().lstrip(".")
    lossless = 1 if ext in LOSSLESS else 0
    if ext in ("m4a", "mp4"):  # ALAC lives in .m4a too
        try:
            import mutagen
            a = mutagen.File(path)
            lossless = 1 if "alac" in str(getattr(a.info, "codec", "")).lower() else 0
        except Exception:
            pass
    return (path, root, str(p.parent), p.name, ext, size, mtime,
            f["title"] or title_from_filename(p.stem), f["artist"], f["albumartist"], f["album"],
            f["composer"], f["genre"], f["tracknumber"], f["discnumber"], f["date"],
            float(info.get("length") or 0), int(info.get("bitrate") or 0), lossless)


def scan(roots: list[str], progress=lambda done, total, msg: None, cancel=lambda: False) -> dict:
    """Incrementally index every audio file under the roots."""
    t0 = time.time()
    with _lock:
        con = connect()
        known = {r["path"]: (r["size"], r["mtime"]) for r in con.execute("SELECT path, size, mtime FROM tracks")}
        seen: set[str] = set()
        todo: list[tuple] = []
        progress(0, 0, "Listing files…")
        for root in roots:
            root = str(Path(root))
            n_listed = 0
            for dirpath, _dirs, files in os.walk(root):
                for fn in files:
                    if os.path.splitext(fn)[1].lower() not in T.AUDIO_EXT:
                        continue
                    full = os.path.join(dirpath, fn)
                    try:
                        st = os.stat(full)
                    except OSError:
                        continue
                    seen.add(full)
                    n_listed += 1
                    if known.get(full) != (st.st_size, st.st_mtime):
                        todo.append((full, root, st.st_size, st.st_mtime))
                    if n_listed % 500 == 0:
                        progress(0, 0, f"Listing files… {len(seen):,}")
                if cancel():
                    return {"ok": False, "cancelled": True}
        total = len(todo)
        done = 0
        batch = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            for row in ex.map(lambda a: _read(*a), todo):
                batch.append(row)
                done += 1
                if len(batch) >= 200 or done == total:
                    con.executemany("INSERT OR REPLACE INTO tracks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", batch)
                    con.commit()
                    batch = []
                    progress(done, total, row[3])
                if cancel():
                    con.commit()
                    return {"ok": False, "cancelled": True, "read": done}
        # drop rows under these roots whose files are gone
        gone = 0
        for root in roots:
            root = str(Path(root))
            rows = [r["path"] for r in con.execute("SELECT path FROM tracks WHERE root = ?", (root,))]
            dead = [(p,) for p in rows if p not in seen]
            if dead:
                con.executemany("DELETE FROM tracks WHERE path = ?", dead)
                gone += len(dead)
        con.commit()
        count = con.execute("SELECT COUNT(*) FROM tracks").fetchone()[0]
        con.close()
    return {"ok": True, "files": len(seen), "read": total, "removed": gone, "indexed": count,
            "seconds": round(time.time() - t0, 1)}


def stats() -> dict:
    con = connect()
    try:
        row = con.execute("SELECT COUNT(*) n, COALESCE(SUM(size),0) b FROM tracks").fetchone()
        roots = [r[0] for r in con.execute("SELECT DISTINCT root FROM tracks")]
        return {"tracks": row["n"], "bytes": row["b"], "roots": roots}
    finally:
        con.close()


def all_tracks() -> list[dict]:
    con = connect()
    try:
        return [dict(r) for r in con.execute("SELECT * FROM tracks")]
    finally:
        con.close()
