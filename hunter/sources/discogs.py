"""Discogs source (public API; optional personal token raises rate limits and unlocks images)."""
from __future__ import annotations

import re

from .. import net
from ..textutil import parse_date, ratio

API = "https://api.discogs.com"
_token = ""


def set_token(tok: str) -> None:
    global _token
    _token = (tok or "").strip()


def _get(path: str, **params):
    headers = {"Authorization": f"Discogs token={_token}"} if _token else None
    return net.fetch_json(API + path, params=params or None, headers=headers)


def _clean_name(n: str) -> str:
    return re.sub(r"\s*\(\d+\)$", "", n or "").strip()


def _artists(lst) -> str:
    out = ""
    for a in lst or []:
        name = a.get("anv") or _clean_name(a.get("name", ""))
        out += name
        j = (a.get("join") or "").strip()
        if j:
            out += f" {j} " if j not in (",",) else ", "
    return re.sub(r"\s+", " ", out).strip()


def search(album: str, artist: str, log=lambda *_: None, limit: int = 6) -> list[dict]:
    q = f"{artist} {album}".strip()
    try:
        d = _get("/database/search", q=q, per_page=25)
    except Exception as e:
        log(f"Discogs: search failed ({e})")
        return []
    res = d.get("results", [])
    log(f"Discogs: search “{q}” → {len(res)} hits")
    scored = []
    for r in res:
        if r.get("type") not in ("master", "release"):
            continue
        title = r.get("title", "")
        a, _, t = title.partition(" - ")
        s = 0.7 * ratio(t or title, album) + 0.3 * (ratio(a, artist) if artist else 0.5)
        if r.get("type") == "master":
            s += 0.03
        scored.append((s, r))
    scored.sort(key=lambda x: -x[0])
    out = []
    seen = set()
    for s, r in scored:
        rid = r.get("master_id") or r.get("id")
        if rid in seen:
            continue
        seen.add(rid)
        out.append({"hit": r, "pre_score": s})
        if len(out) >= limit:
            break
    return out


def load(hit: dict, log=lambda *_: None) -> dict | None:
    r = hit["hit"]
    try:
        if r.get("type") == "master":
            m = _get(f"/masters/{r['id']}")
            rel = _get(f"/releases/{m['main_release']}") if m.get("main_release") else m
            images = m.get("images") or rel.get("images") or []
        else:
            rel = _get(f"/releases/{r['id']}")
            images = rel.get("images") or []
    except Exception as e:
        log(f"Discogs: could not load {r.get('title')} ({e})")
        return None
    return from_release(rel, images)


def load_url(url: str, log=lambda *_: None) -> dict | None:
    m = re.search(r"discogs\.com/(?:[a-z]{2}/)?(release|master)/(\d+)", url)
    if not m:
        return None
    return load({"hit": {"type": m.group(1), "id": int(m.group(2)), "title": url}}, log)


def from_release(rel: dict, images: list) -> dict:
    tracks = []
    disc = 1
    seen_heading = False
    last_no = 0
    for t in rel.get("tracklist", []):
        if t.get("type_") == "heading":
            if seen_heading or tracks:
                disc += 1
            seen_heading = True
            last_no = 0
            continue
        if t.get("type_") not in (None, "track"):
            continue
        pos = (t.get("position") or "").strip()
        d, no = disc, None
        m = re.match(r"^(?:CD|DISC|D)?\s*(\d+)\s*[-.]\s*(\d+)$", pos, re.I)
        if m:
            d, no = int(m.group(1)), int(m.group(2))
        else:
            m = re.match(r"^\D*(\d+)$", pos)
            if m:
                no = int(m.group(1))
                if no <= last_no and no == 1:
                    disc += 1
                d = disc
        if no is None:
            no = last_no + 1
        last_no = no
        remixer = ""
        composer = ""
        for x in t.get("extraartists") or []:
            role = (x.get("role") or "").lower()
            if "remix" in role and not remixer:
                remixer = x.get("anv") or _clean_name(x.get("name", ""))
            if any(k in role for k in ("composed", "written", "music by")) and not composer:
                composer = x.get("anv") or _clean_name(x.get("name", ""))
        tracks.append({
            "disc": d, "track": no, "title": t.get("title", ""),
            "artist": _artists(t.get("artists")) or "", "remixer": remixer,
            "composer": composer, "origin": "", "link": "", "feat": "",
        })
    album_artist = _artists(rel.get("artists"))
    for t in tracks:
        if not t["artist"]:
            t["artist"] = album_artist
    labels = rel.get("labels") or []
    cover = ""
    if images:
        prim = [i for i in images if i.get("type") == "primary"] or images
        cover = prim[0].get("uri") or prim[0].get("resource_url") or ""
    rid = rel.get("id")
    return {
        "source": "Discogs", "source_key": "discogs", "page": rel.get("title", ""),
        "url": rel.get("uri") or (f"https://www.discogs.com/release/{rid}" if rid else ""),
        "title": rel.get("title", ""), "artist": album_artist,
        "date": parse_date(rel.get("released") or "") or str(rel.get("year") or ""),
        "date_raw": rel.get("released_formatted") or rel.get("released") or "",
        "catalog": labels[0].get("catno", "") if labels else "",
        "label": _clean_name(labels[0].get("name", "")) if labels else "",
        "genre": ", ".join((rel.get("styles") or [])[:2] or (rel.get("genres") or [])[:1]),
        "edition": ", ".join(f.get("name", "") for f in (rel.get("formats") or [])[:1]) + (f" · {rel.get('country')}" if rel.get("country") else ""),
        "image_file": "", "cover_url": cover, "tracks": tracks,
        "notes": (rel.get("notes") or "")[:1500], "_enriched": True,
    }
