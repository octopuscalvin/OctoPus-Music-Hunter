"""Composer search: RemyWiki artist profile (aliases + BEMANI song table) matched against the library index."""
from __future__ import annotations

import json
import re
import time

from . import net
from .sources import mediawiki as mw
from .textutil import norm

CACHE = net.app_dir() / "composers"
CACHE.mkdir(exist_ok=True)
PROFILE_TTL = 14 * 24 * 3600

# aliases that are too short / too common to trust on their own
COMMON = {"lion", "king", "taka", "setup", "colors", "m", "x", "dj", "k", "a", "the", "rei", "mc", "kai", "sota", "jun",
          "ryu", "lisa", "nana", "tag", "u1", "yu", "naoki", "kors", "l e d", "led"}
GENERIC_CREDITS = {"", "konami", "bemani sound team", "various", "various artists", "va", "unknown", "unknown artist",
                   "konami kukeiha club", "konami digital entertainment"}


# ---------------------------------------------------------------- RemyWiki profile

def _section(text: str, name: str) -> str:
    m = re.search(r"^==+\s*" + re.escape(name) + r"\s*==+\s*$", text, re.M | re.I)
    if not m:
        return ""
    n = re.search(r"^==[^=].*?==\s*$", text[m.end():], re.M)
    return text[m.end(): m.end() + (n.start() if n else len(text))]


def is_artist_page(text: str) -> bool:
    return bool(re.search(r"^==+\s*Aliases\s*==+", text, re.M | re.I)) or (
        "Artist Information" in text and "BEMANI Songs" in text)


def parse_aliases(text: str, page: str) -> list[dict]:
    out: dict[str, dict] = {}

    def add(name: str, group: bool = False, note: str = ""):
        name = mw.clean(name).strip(" ,;:")
        name = re.sub(r"\s+", " ", name)
        if not name or len(name) > 60:
            return
        k = norm(name)
        if not k:
            return
        if k not in out:
            out[k] = {"name": name, "group": group, "note": note}

    add(page)
    info = re.search(r"\*\s*Name:\s*(.+)", text)
    if info:
        nm = mw.clean(info.group(1))
        m = re.match(r"(.+?)\s*\((.+)\)", nm)
        if m:
            add(m.group(1)); add(m.group(2))
        else:
            add(nm)
    for line in _section(text, "Aliases").splitlines():
        line = line.strip()
        if not line.startswith("*"):
            continue
        line = line.lstrip("*").strip()
        paren = re.findall(r"\(([^()]*)\)", line)
        base = re.sub(r"\([^()]*\)", "", line)
        note = "; ".join(mw.clean(p) for p in paren)
        group = any(re.search(r"\bwith\b|member of", mw.clean(p), re.I) for p in paren)
        for part in re.split(r"\s+/\s+|／", base):
            add(part, group=group, note=note)
        for p in paren:  # "(as シュンヤ / MC instinct-G)" -> those are aliases too
            m = re.match(r"\s*as\s+(.+)", mw.clean(p), re.I)
            if m:
                for part in re.split(r"\s+/\s+", m.group(1)):
                    add(part, note="as")
    return list(out.values())


def parse_songs(text: str) -> list[dict]:
    sec = _section(text, "BEMANI Songs") or _section(text, "Songs")
    rows = []
    for chunk in sec.split("\n|-"):
        lines = [l for l in chunk.strip().splitlines() if l.startswith("|") and not l.startswith("|}") and not l.startswith("|-")]
        if not lines:
            continue
        cells = []
        for l in lines:
            cells += [c.strip() for c in l[1:].split("||")]
        if len(cells) < 3:
            continue
        song = mw.clean(cells[0])
        if not song:
            continue
        flags = [c.strip() for c in cells[4:8]]
        role = [r for r, f in zip(["composition", "arrangement", "lyrics", "vocals"], flags) if "✓" in f or "&#10003;" in f]
        rows.append({"title": song, "link": mw.first_link_target(cells[0]), "credit": mw.clean(cells[1]),
                     "game": mw.clean(cells[2], br=" / "), "genre": mw.clean(cells[3]) if len(cells) > 3 else "",
                     "role": role})
    return rows


def find_profiles(query: str, log=lambda *_: None) -> list[dict]:
    """Return candidate artist pages for a name or alias: [{page, name, aliases, songs}]."""
    q = query.strip()
    titles = [q, q[:1].upper() + q[1:]] + mw.search("remy", q, limit=10)
    texts = mw.get_wikitext("remy", list(dict.fromkeys(titles)))
    seen, out = set(), []
    for t in dict.fromkeys(titles):
        txt = texts.get(t)
        if not txt or not is_artist_page(txt):
            continue
        key = txt[:300]
        if key in seen:
            continue
        seen.add(key)
        page = t
        out.append({"page": page, "aliases": parse_aliases(txt, page), "songs": parse_songs(txt),
                    "url": mw.page_url("remy", page)})
    # prefer the page whose aliases contain the query
    nq = norm(q)
    out.sort(key=lambda p: 0 if any(norm(a["name"]) == nq for a in p["aliases"]) else 1)
    log(f"RemyWiki: {len(out)} artist page(s) for “{q}”")
    return out


def load_profile(page: str, refresh: bool = False) -> dict | None:
    f = CACHE / (re.sub(r'[<>:"/\\|?*]', "_", page) + ".json")
    if f.exists() and not refresh and time.time() - f.stat().st_mtime < PROFILE_TTL:
        return json.loads(f.read_text("utf-8"))
    txt = mw.get_wikitext("remy", [page]).get(page)
    if not txt or not is_artist_page(txt):
        return None
    prof = {"page": page, "aliases": parse_aliases(txt, page), "songs": parse_songs(txt), "url": mw.page_url("remy", page)}
    f.write_text(json.dumps(prof, ensure_ascii=False), "utf-8")
    return prof


# ---------------------------------------------------------------- matching

_DECOR = re.compile(r"\s*(?:[\(\[（【「『]|\s-|\s～|\s~).*$")


_TRACKNO = re.compile(r"^\s*\d{1,3}\s*(?:[.\-_)]\s*|\s+)(?=\S)")


def title_keys(title: str) -> list[str]:
    """Normalised title, plus variants without a version suffix and without a leading track number ("24.GRADIUSIC CYBER")."""
    out = []
    for t in dict.fromkeys([title or "", _TRACKNO.sub("", title or "")]):
        for v in (t, _DECOR.sub("", t).strip()):
            k = norm(v)
            if k and k not in out:
                out.append(k)
    return out


_SEGMENTS = re.compile(r"\s*(?:\bfeat\.?|\bft\.?|\bvs\.?|×|&|,|/|\bx\b|\bwith\b|\band\b|[()\"'“”「」『』])\s*", re.I)


def _segments(credit: str) -> set[str]:
    return {norm(s) for s in _SEGMENTS.split(credit or "") if norm(s)}


def _is_cjk(s: str) -> bool:
    return any("぀" <= c <= "ヿ" or "一" <= c <= "鿿" for c in s)


def _alias_matchers(aliases: list[dict]):
    out = []
    for a in aliases:
        n = norm(a["name"])
        if not n:
            continue
        raw = a["name"].strip()
        # only plain short words are risky ("TAKA", "KING", "M"); "L.E.D." / "L.E.D.-G" are distinctive
        ambiguous = n in COMMON or len(n.replace(" ", "")) <= 2 or bool(re.fullmatch(r"[A-Za-z]{1,4}", raw))
        out.append((n, tuple(n.split()), _is_cjk(n), ambiguous, a["name"]))
    # longest first so "D.J.SETUP" wins over "SETUP"
    out.sort(key=lambda m: -len(m[0]))
    return out


def _find_alias(field_norm: str, field_tokens: tuple, matchers) -> tuple | None:
    if not field_norm:
        return None
    for n, toks, cjk, amb, name in matchers:
        if cjk:
            if n.replace(" ", "") in field_norm.replace(" ", ""):
                return name, amb
        else:
            k = len(toks)
            for i in range(len(field_tokens) - k + 1):
                if field_tokens[i:i + k] == toks:
                    return name, amb
    return None


def match_library(rows: list[dict], profile: dict) -> list[dict]:
    matchers = _alias_matchers(profile["aliases"])
    songs: dict[str, dict] = {}
    for s in profile["songs"]:
        for k in title_keys(s["title"]):
            songs.setdefault(k, s)
    out = []
    for r in rows:
        art, comp, aart = norm(r["artist"]), norm(r["composer"]), norm(r["albumartist"])
        hit = _find_alias(art, tuple(art.split()), matchers) or _find_alias(comp, tuple(comp.split()), matchers)
        album_hit = None if hit else _find_alias(aart, tuple(aart.split()), matchers)
        # a short / common alias ("M", "TAKA") only counts as a whole credit segment, not inside "Asuka.M"
        for which in ("hit", "album_hit"):
            h = hit if which == "hit" else album_hit
            if h and h[1]:
                segs = _segments(r["artist"]) | _segments(r["composer"]) if which == "hit" else _segments(r["albumartist"])
                if norm(h[0]) not in segs:
                    if which == "hit":
                        hit = None
                    else:
                        album_hit = None
        song = None
        for k in title_keys(r["title"]):
            if k in songs and len(k.replace(" ", "")) >= 3:
                song = songs[k]
                break
        conf, reason = _grade(r, song, hit, album_hit, art)
        if not conf:
            continue
        alias = (hit or album_hit or (None,))[0] or ""
        out.append({**r, "confidence": conf, "reason": reason, "alias": alias,
                    "song_credit": song["credit"] if song else "", "game": song["game"] if song else "",
                    "role": ", ".join(song["role"]) if song else ""})
    out.sort(key=lambda x: (CONF_ORDER[x["confidence"]], norm(x["title"]), x["path"]))
    return out


CONF_ORDER = {"sure": 0, "arrangement": 1, "likely": 2, "check": 3}
_NOISE = {"feat", "ft", "vs", "bemani", "sound", "team", "with", "and", "the", "dj", "remix", "mix"}


def _credit_overlap(file_credit: str, table_credit: str) -> bool:
    """Does the file's artist share a name with the RemyWiki song-list credit ("夏色ビキニのPrim" ~ "夏色ビキニのPrim")?"""
    a, b = _segments(file_credit), _segments(table_credit)
    if a & b:
        return True
    ta = {t for s in a for t in s.split() if t not in _NOISE and len(t) > 2}
    tb = {t for s in b for t in s.split() if t not in _NOISE and len(t) > 2}
    return bool(ta & tb)


def _grade(r: dict, song: dict | None, hit, album_hit, art: str) -> tuple[str | None, str]:
    """Sure / Arrangement / Likely / Check.

    composition in the song list -> Sure; arrangement only -> Arrangement;
    alias in credit without a song-list title -> Likely; weaker evidence -> Check."""
    alias_ok = bool(hit) or bool(album_hit and not album_hit[1])
    if song:
        roles = set(song["role"])
        exact = norm(song["title"]) in {norm(r["title"]), norm(_TRACKNO.sub("", r["title"] or ""))}
        tied = alias_ok or art in GENERIC_CREDITS or _credit_overlap(r["artist"], song["credit"])
        if "composition" in roles:
            if exact and tied:
                return "sure", "composed it (song list)"
            return "likely", "composed it · " + ("variant / remix title" if not exact else "credited to another name")
        if "arrangement" in roles:
            if tied:
                return "arrangement", "arranged it (song list)"
            return "check", "arranged it · credited to another name"
        if not roles:  # no role flags in the table row
            return ("likely" if tied else "check"), "in song list"
        return ("likely" if tied else "check"), f"{', '.join(sorted(roles))} only"
    if hit:
        return "likely", "alias in credit" if not hit[1] else "short alias = whole credit"
    if album_hit and not album_hit[1]:
        return "check", "album artist only"
    return None, ""
