"""Deep search fallback: general web search for the CD, then follow known-good links.

Google blocks automated queries, so the app searches DuckDuckGo's HTML endpoint,
and also offers a one-click "open in Google" for the user's own browser.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, quote_plus, unquote, urlparse

from bs4 import BeautifulSoup

from .. import net

KNOWN = {
    "remywiki.com": "RemyWiki",
    "silentblue.remywiki.com": "SilentBlue",
    "bemaniwiki.com": "BEMANIWiki",
    "discogs.com": "Discogs",
    "vgmdb.net": "VGMdb",
    "musicbrainz.org": "MusicBrainz",
}


def google_url(q: str) -> str:
    return "https://www.google.com/search?q=" + quote_plus(q)


def search(q: str, log=lambda *_: None) -> list[dict]:
    try:
        html = net.fetch("https://html.duckduckgo.com/html/", method="POST", data={"q": q}, browser=True)
    except Exception as e:
        log(f"Web search failed ({e})")
        return []
    soup = BeautifulSoup(html, "lxml")
    out = []
    for a in soup.select("a.result__a"):
        href = a.get("href") or ""
        if "uddg=" in href:
            href = unquote(parse_qs(urlparse(href).query).get("uddg", [href])[0])
        if href.startswith("//"):
            href = "https:" + href
        host = urlparse(href).netloc.lower().removeprefix("www.")
        site = next((v for k, v in KNOWN.items() if host == k or host.endswith("." + k)), "")
        snippet = ""
        res = a.find_parent(class_="result")
        if res:
            sn = res.select_one(".result__snippet")
            snippet = sn.get_text(" ", strip=True) if sn else ""
        out.append({"title": a.get_text(" ", strip=True), "url": href, "site": site or host, "known": bool(site),
                    "snippet": snippet})
    log(f"Web search “{q}” → {len(out)} results ({sum(1 for x in out if x['known'])} on known music sites)")
    return out


def remywiki_title(url: str) -> tuple[str, str] | None:
    """('remy'|'silentblue', 'Page Title') from a wiki URL."""
    p = urlparse(url)
    host = p.netloc.lower().removeprefix("www.")
    wiki = "silentblue" if host.startswith("silentblue.") else ("remy" if host.endswith("remywiki.com") else "")
    if not wiki:
        return None
    if "title=" in p.query:
        t = parse_qs(p.query).get("title", [""])[0]
    else:
        t = unquote(p.path.lstrip("/"))
    t = t.replace("_", " ").strip()
    if not t or re.match(r"(?:Special|File|Category|Talk):", t):
        return None
    return wiki, t


def vgmdb_album(url: str, log=lambda *_: None) -> dict | None:
    """Best-effort VGMdb via the community JSON mirror (vgmdb.info). Returns a candidate or None."""
    m = re.search(r"vgmdb\.net/album/(\d+)", url)
    if not m:
        return None
    try:
        d = net.fetch_json(f"https://vgmdb.info/album/{m.group(1)}", params={"format": "json"}, timeout=15)
    except Exception as e:
        log(f"VGMdb mirror unavailable ({e.__class__.__name__}); link kept for manual check")
        return None
    from ..textutil import parse_date
    tracks = []
    for di, disc in enumerate(d.get("discs") or [], 1):
        for ti, t in enumerate(disc.get("tracks") or [], 1):
            names = t.get("names") or {}
            title = names.get("English") or names.get("Romaji") or next(iter(names.values()), "")
            tracks.append({"disc": di, "track": ti, "title": title, "artist": "", "remixer": "",
                           "composer": "", "origin": "", "link": "", "feat": ""})
    def pick(names):
        if isinstance(names, dict):
            return names.get("en") or names.get("English") or next(iter(names.values()), "")
        return names or ""
    arts = ", ".join(pick(a.get("names")) for a in (d.get("composers") or d.get("performers") or [])[:3])
    pub = d.get("publisher") or d.get("label") or {}
    return {
        "source": "VGMdb", "source_key": "vgmdb", "page": url, "url": url,
        "title": pick(d.get("names")) or d.get("name", ""), "artist": arts,
        "date": parse_date(d.get("release_date") or ""), "date_raw": d.get("release_date") or "",
        "catalog": d.get("catalog") or "", "label": pick(pub.get("names")) if isinstance(pub, dict) else "",
        "genre": "", "edition": d.get("media_format") or "", "image_file": "",
        "cover_url": d.get("picture_full") or d.get("picture_small") or "", "tracks": tracks,
        "notes": (d.get("notes") or "")[:1500], "_enriched": True,
    }
