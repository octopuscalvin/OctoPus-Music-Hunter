"""RemyWiki / SilentBlue (MediaWiki) album source.

Album pages use templates like:
  {{Album Header|title|artist|[[Image:x.jpg|200px]]|June 29th, 2007|LC-1556~7|Label|...
     {{Album Category|DISC 1 ...}}
     {{Album Song2|01. [[Quickening]]|[[AC DMX 2nd|Dance Maniax 2ndMIX]]}}
  }}
"""
from __future__ import annotations

import re
from urllib.parse import quote

from .. import net
from ..textutil import norm, parse_date, ratio

WIKIS = {
    "remy": {"name": "RemyWiki", "base": "https://remywiki.com"},
    "silentblue": {"name": "SilentBlue", "base": "https://silentblue.remywiki.com"},
}


# ---------------------------------------------------------------- wikitext utils

def iter_templates(text: str):
    """Yield (start, name, params[list[str]]) for every template, nested included, in order."""
    out = []
    stack = []
    i = 0
    n = len(text)
    while i < n - 1:
        two = text[i:i + 2]
        if two == "{{":
            stack.append(i)
            i += 2
            continue
        if two == "}}" and stack:
            s = stack.pop()
            body = text[s + 2:i]
            parts = _split_top(body)
            if parts:
                out.append((s, parts[0].strip(), parts[1:]))
            i += 2
            continue
        i += 1
    out.sort(key=lambda x: x[0])
    return out


def _split_top(body: str) -> list[str]:
    parts, depth_t, depth_l, cur = [], 0, 0, []
    i = 0
    while i < len(body):
        two = body[i:i + 2]
        if two == "{{":
            depth_t += 1; cur.append(two); i += 2; continue
        if two == "}}" and depth_t:
            depth_t -= 1; cur.append(two); i += 2; continue
        if two == "[[":
            depth_l += 1; cur.append(two); i += 2; continue
        if two == "]]" and depth_l:
            depth_l -= 1; cur.append(two); i += 2; continue
        c = body[i]
        if c == "|" and depth_t == 0 and depth_l == 0:
            parts.append("".join(cur)); cur = []
        else:
            cur.append(c)
        i += 1
    parts.append("".join(cur))
    return parts


_LINK = re.compile(r"\[\[([^\[\]|]+)(?:\|([^\[\]]*))?\]\]")
_FILE_LINK = re.compile(r"\[\[(?:Image|File):[^\]]*\]\]", re.I)


def clean(s: str, br: str = " ") -> str:
    if not s:
        return ""
    s = _FILE_LINK.sub("", s)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = _LINK.sub(lambda m: (m.group(2) if m.group(2) is not None else m.group(1)), s)
    s = re.sub(r"\[https?://\S+\s+([^\]]+)\]", r"\1", s)
    s = re.sub(r"<br\s*/?>", br, s, flags=re.I)
    s = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", "", s, flags=re.I | re.S)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("'''", "").replace("''", "")
    s = s.replace("&amp;", "&").replace("&nbsp;", " ")
    return re.sub(r"[ \t]+", " ", s).strip()


def first_link_target(s: str) -> str:
    for m in _LINK.finditer(s):
        t = m.group(1).strip()
        if not re.match(r"(?:Image|File|Category):", t, re.I):
            return t
    return ""


# ---------------------------------------------------------------- API

def _api(wiki: str, **params):
    params.setdefault("format", "json")
    params.setdefault("formatversion", 2)
    return net.fetch_json(WIKIS[wiki]["base"] + "/api.php", params=params)


def search(wiki: str, query: str, limit: int = 10) -> list[str]:
    try:
        d = _api(wiki, action="query", list="search", srsearch=query, srlimit=limit)
        return [x["title"] for x in d.get("query", {}).get("search", [])]
    except Exception:
        return []


def get_wikitext(wiki: str, titles: list[str]) -> dict[str, str]:
    """Batch fetch wikitext; returns {requested_or_resolved_title: text} following redirects."""
    out: dict[str, str] = {}
    titles = [t for t in dict.fromkeys(titles) if t]
    for i in range(0, len(titles), 40):
        chunk = titles[i:i + 40]
        try:
            d = _api(wiki, action="query", prop="revisions", rvprop="content", rvslots="main",
                     titles="|".join(chunk), redirects=1)
        except Exception:
            continue
        q = d.get("query", {})
        alias: dict[str, str] = {}
        for k in ("normalized", "redirects"):
            for x in q.get(k, []):
                alias[x["from"]] = x["to"]
        texts = {}
        for p in q.get("pages", []):
            revs = p.get("revisions")
            if revs:
                texts[p["title"]] = revs[0]["slots"]["main"]["content"]
        for t in chunk:
            r = t
            for _ in range(3):
                r = alias.get(r, r)
            if r in texts:
                out[t] = texts[r]
        for k, v in texts.items():
            out.setdefault(k, v)
    return out


def image_url(wiki: str, filename: str) -> str:
    if not filename:
        return ""
    try:
        d = _api(wiki, action="query", prop="imageinfo", iiprop="url", titles="File:" + filename)
        for p in d.get("query", {}).get("pages", []):
            ii = p.get("imageinfo")
            if ii:
                return ii[0]["url"]
    except Exception:
        pass
    return ""


def page_url(wiki: str, title: str) -> str:
    return f"{WIKIS[wiki]['base']}/{quote(title.replace(' ', '_'))}"


# ---------------------------------------------------------------- album parsing

def parse_album_page(wiki: str, title: str, text: str) -> list[dict]:
    """Return one candidate per {{Album Header}} edition found on the page."""
    temps = iter_templates(text)
    headers = [(s, p) for s, name, p in temps if name.lower().startswith("album header")]
    # section headings give edition labels ("Album Information (Original Release)")
    heads = [(m.start(), m.group(1).strip()) for m in re.finditer(r"^==+\s*(.+?)\s*==+\s*$", text, re.M)]
    intro = clean(re.split(r"^==", text, maxsplit=1, flags=re.M)[0], br="\n")
    intro = re.sub(r"^=.*=\s*$", "", intro, flags=re.M).strip()

    if not headers:
        tracks = _songs_from(temps, 0, len(text))
        if len(tracks) < 2:
            tracks = _plain_tracklist(text)
        if len(tracks) < 2:
            return []
        return [_cand(wiki, title, title, "", "", "", "", "", "", tracks, intro)]

    cands = []
    bounds = [s for s, _ in headers] + [len(text)]
    for idx, (s, p) in enumerate(headers):
        def get(i, p=p):
            return p[i] if i < len(p) else ""
        alb = clean(get(0))
        artist = clean(get(1))
        img = ""
        m = re.search(r"\[\[(?:Image|File):([^|\]]+)", get(2), re.I)
        if m:
            img = m.group(1).strip()
        date_raw = clean(get(3))
        catalog = clean(get(4))
        label = clean(get(5))
        edition = ""
        prev = [h for h in heads if h[0] < s]
        if prev:
            mm = re.search(r"\(([^)]+)\)", prev[-1][1])
            edition = mm.group(1) if mm else ("" if "album information" in prev[-1][1].lower() else prev[-1][1])
        tracks = _songs_from(temps, s, bounds[idx + 1])
        cands.append(_cand(wiki, title, alb or title, artist, img, date_raw, catalog, label,
                           edition, tracks, intro))
    return cands


def _cand(wiki, page, alb, artist, img, date_raw, catalog, label, edition, tracks, intro):
    return {
        "source": WIKIS[wiki]["name"], "source_key": wiki, "page": page,
        "url": page_url(wiki, page), "title": alb, "artist": artist,
        "date": parse_date(date_raw), "date_raw": date_raw, "catalog": catalog,
        "label": label, "genre": "", "edition": edition, "image_file": img,
        "cover_url": "", "tracks": tracks, "notes": intro[:1500],
    }


def _songs_from(temps, start: int, end: int) -> list[dict]:
    tracks = []
    disc = 1
    seen_cat = False
    last_no = 0
    for s, name, p in temps:
        if s < start or s >= end:
            continue
        lname = name.lower()
        if lname.startswith("album category"):
            label = clean(p[0] if p else "")
            m = re.search(r"(?:disc|cd|disk)\s*[-_ ]?(\d+)", label, re.I)
            if m:
                disc = int(m.group(1))
            elif seen_cat and tracks:
                disc += 1
            seen_cat = True
            last_no = 0
            continue
        if not lname.startswith("album song"):
            continue
        if not p:
            continue
        first = p[0]
        m = re.match(r"\s*(\d{1,3})\s*[.:)]?\s*(.*)", first, re.S)
        if not m:
            continue
        no = int(m.group(1))
        if no <= last_no and no == 1 and tracks and not seen_cat:
            disc += 1
        last_no = no
        rest = m.group(2)
        main, _, extra = _br_split(rest)
        remixer = ""
        mm = re.search(r"remix(?:ed)?\s+by\s+(.+)", clean(extra), re.I)
        if mm:
            remixer = mm.group(1).strip()
        feat = ""
        mf = re.search(r"(?:feat\.|vocals?\s+by|sung\s+by)\s*(.+)", clean(extra), re.I)
        if mf:
            feat = mf.group(1).strip()
        origin = clean(p[1], br=" / ") if len(p) > 1 else ""
        tracks.append({
            "disc": disc, "track": no, "title": clean(main), "link": first_link_target(main),
            "remixer": remixer, "feat": feat, "origin": origin, "artist": "", "composer": "",
        })
    return tracks


def _br_split(s: str) -> tuple[str, str, str]:
    parts = re.split(r"<br\s*/?>", s, maxsplit=1, flags=re.I)
    return parts[0], "", parts[1] if len(parts) > 1 else ""


def _plain_tracklist(text: str) -> list[dict]:
    tracks = []
    disc = 1
    last = 0
    for line in text.splitlines():
        md = re.match(r"\s*=+\s*.*?(?:disc|cd)\s*(\d+).*?=+\s*$", line, re.I)
        if md:
            disc = int(md.group(1)); last = 0; continue
        m = re.match(r"\s*[#*]?\s*(\d{1,2})\s*[.:)]\s+(.+)", line)
        if m:
            no = int(m.group(1))
            if no == 1 and last > 1:
                disc += 1
            last = no
            tracks.append({"disc": disc, "track": no, "title": clean(m.group(2)), "link": first_link_target(m.group(2)),
                           "remixer": "", "feat": "", "origin": "", "artist": "", "composer": ""})
    return tracks


# ---------------------------------------------------------------- song pages

_INFO = re.compile(r"^\s*([A-Za-z/ ]{3,40}?)\s*:\s*(.+?)\s*(?:<br\s*/?>)?\s*$", re.M)


def parse_song_page(text: str) -> dict:
    info = {}
    block = text.split("== Song Information ==", 1)[-1][:3000] if "Song Information" in text else text[:3000]
    for m in _INFO.finditer(block):
        k = m.group(1).strip().lower()
        if k not in info:
            info[k] = clean(m.group(2))
    return {
        "artist": info.get("artist", ""),
        "composer": info.get("composition/arrangement") or info.get("composition") or info.get("music") or "",
        "lyrics": info.get("lyrics/vocals") or info.get("lyrics") or info.get("vocals") or "",
        "genre": info.get("genre", ""),
        "bpm": info.get("bpm", ""),
    }


def enrich(cand: dict, log=lambda *_: None) -> dict:
    """Fill track artists/composers from song pages + resolve cover URL (in place)."""
    wiki = cand["source_key"]
    if cand.get("_enriched"):
        return cand
    if cand.get("image_file") and not cand.get("cover_url"):
        cand["cover_url"] = image_url(wiki, cand["image_file"])
    links = [t["link"] for t in cand["tracks"] if t.get("link")]
    if links:
        log(f"{cand['source']}: reading {len(set(links))} song pages")
        pages = get_wikitext(wiki, links)
        for t in cand["tracks"]:
            txt = pages.get(t.get("link", ""))
            if not txt:
                continue
            info = parse_song_page(txt)
            t["song_artist"] = info["artist"]
            t["composer"] = info["composer"]
            t["genre"] = info["genre"]
            if t["remixer"]:
                t["artist"] = t["remixer"]
            elif info["artist"]:
                t["artist"] = info["artist"]
    for t in cand["tracks"]:
        if not t["artist"]:
            t["artist"] = t["remixer"] or cand.get("artist", "")
    cand["_enriched"] = True
    return cand


# ---------------------------------------------------------------- search entry

def find_albums(wiki: str, album: str, artist: str, extra_titles: list[str] | None = None,
                log=lambda *_: None) -> list[dict]:
    queries = [q for q in dict.fromkeys([album, f"{artist} {album}".strip(), f'"{album}"']) if q.strip()]
    titles: list[str] = list(extra_titles or [])
    for q in queries:
        found = search(wiki, q)
        log(f"{WIKIS[wiki]['name']}: search “{q}” → {len(found)} hits")
        titles += found
    # exact-title guesses first (MediaWiki capitalises the first letter)
    if album:
        titles = [album[:1].upper() + album[1:], album] + titles
    titles = list(dict.fromkeys(titles))[:20]
    if not titles:
        return []
    texts = get_wikitext(wiki, titles)
    cands = []
    seen_pages = set()
    for t in titles:
        txt = texts.get(t)
        if not txt:
            continue
        key = norm(txt[:400])
        if key in seen_pages:
            continue
        seen_pages.add(key)
        if "album header" not in txt.lower() and "album song" not in txt.lower():
            continue
        for c in parse_album_page(wiki, t, txt):
            c["title_score"] = ratio(c["title"], album) if album else 0
            cands.append(c)
    return cands
