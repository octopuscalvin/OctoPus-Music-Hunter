"""Apple Music / iTunes Store source via the public iTunes Search API (no key needed)."""
from __future__ import annotations

from .. import net
from ..textutil import parse_date, ratio

SEARCH = "https://itunes.apple.com/search"
LOOKUP = "https://itunes.apple.com/lookup"
STORES = ("JP", "US")   # JP first: BEMANI / Japanese releases keep their native titles


def _big_art(url: str) -> str:
    return url.replace("100x100bb", "1400x1400bb") if url else ""


def search(album: str, artist: str, log=lambda *_: None, limit: int = 3) -> list[dict]:
    hits: dict[int, tuple[float, dict, str]] = {}
    term = f"{artist} {album}".strip() if artist else album
    for country in STORES:
        for q in dict.fromkeys([term, album]):
            if not q:
                continue
            try:
                d = net.fetch_json(SEARCH, params={"term": q, "entity": "album", "limit": 15, "country": country})
            except Exception as e:
                log(f"Apple Music ({country}): search failed ({e.__class__.__name__})")
                continue
            res = d.get("results", [])
            log(f"Apple Music ({country}): “{q}” → {len(res)} albums")
            for r in res:
                cid = r.get("collectionId")
                s = 0.75 * ratio(r.get("collectionName"), album) + 0.25 * (ratio(r.get("artistName"), artist) if artist else 0.5)
                if cid and (cid not in hits or hits[cid][0] < s):
                    hits[cid] = (s, r, country)
    best = sorted(hits.values(), key=lambda x: -x[0])[:limit]
    out = []
    for _s, r, country in best:
        c = load(r["collectionId"], country, log)
        if c:
            out.append(c)
    return out


def load(cid: int, country: str, log=lambda *_: None) -> dict | None:
    try:
        d = net.fetch_json(LOOKUP, params={"id": cid, "entity": "song", "country": country, "limit": 200})
    except Exception as e:
        log(f"Apple Music: lookup failed ({e.__class__.__name__})")
        return None
    res = d.get("results", [])
    if not res:
        return None
    alb = next((x for x in res if x.get("wrapperType") == "collection"), res[0])
    songs = [x for x in res if x.get("wrapperType") == "track"]
    discs = {s.get("discNumber") or 1 for s in songs}
    tracks = [{
        "disc": s.get("discNumber") or 1, "track": s.get("trackNumber"), "title": s.get("trackName", ""),
        "artist": s.get("artistName", ""), "remixer": "", "composer": "", "origin": "", "link": "", "feat": "",
        "length": round((s.get("trackTimeMillis") or 0) / 1000),
    } for s in sorted(songs, key=lambda s: (s.get("discNumber") or 1, s.get("trackNumber") or 0))]
    copyright_ = (alb.get("copyright") or "").replace("℗", "").strip()
    label = copyright_.split(" ", 1)[1] if copyright_[:4].isdigit() and " " in copyright_ else copyright_
    return {
        "source": "Apple Music", "source_key": "apple", "page": str(cid),
        "url": alb.get("collectionViewUrl", "").split("?")[0],
        "title": alb.get("collectionName", ""), "artist": alb.get("artistName", ""),
        "date": parse_date((alb.get("releaseDate") or "")[:10]), "date_raw": alb.get("releaseDate", ""),
        "catalog": "", "label": label, "genre": alb.get("primaryGenreName", ""),
        "edition": f"{country} store · {len(discs)} disc{'s' if len(discs) > 1 else ''}",
        "image_file": "", "cover_url": _big_art(alb.get("artworkUrl100", "")), "tracks": tracks,
        "notes": alb.get("copyright", ""), "_enriched": True,
    }
