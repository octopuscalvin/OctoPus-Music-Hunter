"""BEMANIWiki 2nd (PukiWiki) source.

BEMANIWiki is organised around games, not albums, so we:
  1. full-text search the album title (POST, the GET form ignores the word),
  2. prefer pages whose name contains the album title (album / soundtrack pages),
  3. pull song→artist pairs from any table with アーティスト + 曲名/タイトル columns.
The page list is also returned as reference links.
"""
from __future__ import annotations

import re
from urllib.parse import quote

from bs4 import BeautifulSoup

from .. import net
from ..textutil import norm, ratio

BASE = "https://bemaniwiki.com/index.php"


def page_url(name: str) -> str:
    return f"{BASE}?{quote(name, safe='')}"


def search(word: str) -> list[str]:
    try:
        html = net.fetch(BASE, method="POST", data={"cmd": "search", "word": word, "type": "AND",
                                                     "encode_hint": "ぷ"}, browser=True)
    except Exception:
        return []
    soup = BeautifulSoup(html, "lxml")
    body = soup.select_one("#body") or soup
    names = []
    for a in body.select("li a"):
        href = a.get("href") or ""
        if "cmd=read" in href and "page=" in href:
            names.append(a.get_text(strip=True))
    return names


def _tables(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    rows_out = []
    for table in soup.select("#body table"):
        header = None
        for tr in table.select("tr"):
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
            if not cells:
                continue
            joined = " ".join(cells)
            if ("アーティスト" in joined or "ARTIST" in joined.upper()) and (
                    "曲名" in joined or "タイトル" in joined or "TITLE" in joined.upper()):
                header = cells
                continue
            if header and len(cells) >= 2:
                def col(*names):
                    for i, h in enumerate(header):
                        if any(n in h or n in h.upper() for n in names) and i < len(cells):
                            return cells[i]
                    return ""
                title = col("曲名", "タイトル", "TITLE")
                artist = col("アーティスト", "ARTIST")
                if title:
                    rows_out.append({"title": title, "artist": artist,
                                     "genre": col("ジャンル", "GENRE"), "bpm": col("BPM")})
    return rows_out


def find(album: str, artist: str, local_titles: list[str], log=lambda *_: None) -> tuple[list[dict], list[dict]]:
    """Return (candidates, reference_links)."""
    names = search(album) if album else []
    log(f"BEMANIWiki: search “{album}” → {len(names)} pages")
    refs = [{"source": "BEMANIWiki", "title": n, "url": page_url(n)} for n in names[:15]]
    nalb = norm(album)
    album_pages = [n for n in names if nalb and nalb in norm(n)]
    cands = []
    for name in album_pages[:3]:
        try:
            html = net.fetch(BASE, params={"cmd": "read", "page": name}, browser=True)
        except Exception:
            continue
        rows = _tables(html)
        if len(rows) < 2:
            continue
        tracks = [{"disc": None, "track": i + 1, "title": r["title"], "artist": r["artist"],
                   "remixer": "", "composer": "", "origin": "", "link": "", "feat": "",
                   "genre": r.get("genre", "")} for i, r in enumerate(rows)]
        cands.append({
            "source": "BEMANIWiki", "source_key": "bemaniwiki", "page": name, "url": page_url(name),
            "title": album, "artist": artist, "date": "", "date_raw": "", "catalog": "",
            "label": "", "genre": "", "edition": name, "image_file": "", "cover_url": "",
            "tracks": tracks, "notes": "", "_enriched": True, "title_only": True,
        })
    # Song-level lookup: for game list pages, harvest artists for our local titles
    if not cands and local_titles and names:
        wanted = {norm(t): t for t in local_titles if t}
        found: dict[str, dict] = {}
        for name in names[:4]:
            try:
                html = net.fetch(BASE, params={"cmd": "read", "page": name}, browser=True)
            except Exception:
                continue
            for r in _tables(html):
                key = norm(r["title"])
                for wk in wanted:
                    if wk not in found and (key == wk or (len(wk) > 4 and ratio(key, wk) > 0.9)):
                        found[wk] = r
        if found:
            log(f"BEMANIWiki: matched {len(found)} songs on game list pages")
            cands.append({
                "source": "BEMANIWiki", "source_key": "bemaniwiki", "page": "song lists",
                "url": refs[0]["url"] if refs else BASE, "title": album, "artist": artist,
                "date": "", "date_raw": "", "catalog": "", "label": "", "genre": "",
                "edition": "song artists from game lists", "image_file": "", "cover_url": "",
                "tracks": [{"disc": None, "track": None, "title": r["title"], "artist": r["artist"],
                            "remixer": "", "composer": "", "origin": "", "link": "", "feat": "",
                            "genre": r.get("genre", "")} for r in found.values()],
                "notes": "", "_enriched": True, "title_only": True, "partial": True,
            })
    return cands, refs
