"""Spotify source via the official Web API (Client Credentials flow).

Needs the user's own free app keys from https://developer.spotify.com/dashboard
(Create app → copy Client ID + Client Secret). Nothing else is used.
"""
from __future__ import annotations

import base64
import time

import requests

from .. import net
from ..textutil import parse_date, ratio

API = "https://api.spotify.com/v1"
_creds = {"id": "", "secret": ""}
_tok = {"value": "", "exp": 0.0}


def set_credentials(client_id: str, client_secret: str) -> None:
    _creds["id"] = (client_id or "").strip()
    _creds["secret"] = (client_secret or "").strip()
    _tok.update(value="", exp=0.0)


def configured() -> bool:
    return bool(_creds["id"] and _creds["secret"])


def search_url(q: str) -> str:
    from urllib.parse import quote
    return "https://open.spotify.com/search/" + quote(q)


def _token() -> str:
    if _tok["value"] and time.time() < _tok["exp"] - 60:
        return _tok["value"]
    basic = base64.b64encode(f"{_creds['id']}:{_creds['secret']}".encode()).decode()
    r = requests.post("https://accounts.spotify.com/api/token", data={"grant_type": "client_credentials"},
                      headers={"Authorization": f"Basic {basic}"}, timeout=20)
    if r.status_code in (400, 401):
        raise PermissionError("Spotify rejected the Client ID / Secret")
    r.raise_for_status()
    d = r.json()
    _tok.update(value=d["access_token"], exp=time.time() + int(d.get("expires_in", 3600)))
    return _tok["value"]


def _get(path: str, **params):
    return net.fetch_json(API + path, params=params or None, headers={"Authorization": f"Bearer {_token()}"})


def test() -> str:
    _token()
    return "ok"


def search(album: str, artist: str, log=lambda *_: None, limit: int = 3) -> list[dict]:
    q = f"{album} {artist}".strip()
    hits = {}
    for market in ("JP", "US"):
        try:
            d = _get("/search", q=q, type="album", limit=15, market=market)
        except PermissionError:
            raise
        except Exception as e:
            log(f"Spotify ({market}): search failed ({e.__class__.__name__})")
            continue
        items = (d.get("albums") or {}).get("items") or []
        log(f"Spotify ({market}): “{q}” → {len(items)} albums")
        for a in items:
            names = ", ".join(x.get("name", "") for x in a.get("artists") or [])
            s = 0.75 * ratio(a.get("name"), album) + 0.25 * (ratio(names, artist) if artist else 0.5)
            if a["id"] not in hits or hits[a["id"]][0] < s:
                hits[a["id"]] = (s, a, market)
    out = []
    for _s, a, market in sorted(hits.values(), key=lambda x: -x[0])[:limit]:
        c = load(a["id"], market, log)
        if c:
            out.append(c)
    return out


def load(album_id: str, market: str, log=lambda *_: None) -> dict | None:
    try:
        a = _get(f"/albums/{album_id}", market=market)
        items = list((a.get("tracks") or {}).get("items") or [])
        nxt = (a.get("tracks") or {}).get("next")
        while nxt and len(items) < 400:
            page = net.fetch_json(nxt, headers={"Authorization": f"Bearer {_token()}"})
            items += page.get("items") or []
            nxt = page.get("next")
    except Exception as e:
        log(f"Spotify: could not load album ({e.__class__.__name__})")
        return None
    discs = {t.get("disc_number") or 1 for t in items}
    tracks = [{
        "disc": t.get("disc_number") or 1, "track": t.get("track_number"), "title": t.get("name", ""),
        "artist": ", ".join(x.get("name", "") for x in t.get("artists") or []),
        "remixer": "", "composer": "", "origin": "", "link": "", "feat": "",
        "length": round((t.get("duration_ms") or 0) / 1000),
    } for t in items]
    imgs = sorted(a.get("images") or [], key=lambda i: -(i.get("width") or 0))
    upc = (a.get("external_ids") or {}).get("upc", "")
    return {
        "source": "Spotify", "source_key": "spotify", "page": album_id,
        "url": (a.get("external_urls") or {}).get("spotify", ""),
        "title": a.get("name", ""), "artist": ", ".join(x.get("name", "") for x in a.get("artists") or []),
        "date": parse_date(a.get("release_date") or "") or (a.get("release_date") or ""),
        "date_raw": a.get("release_date", ""), "catalog": "", "label": a.get("label", ""),
        "genre": ", ".join((a.get("genres") or [])[:2]),
        "edition": f"{market} market · {len(discs)} disc{'s' if len(discs) > 1 else ''}" + (f" · UPC {upc}" if upc else ""),
        "image_file": "", "cover_url": imgs[0]["url"] if imgs else "", "tracks": tracks,
        "notes": "\n".join(c.get("text", "") for c in a.get("copyrights") or []), "_enriched": True,
    }
