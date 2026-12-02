"""Boss-song list for every BEMANI series, compiled from RemyWiki.

Two sources, merged:
  1. every arcade version page ("AC …"): songs listed under a boss category
     (EXTRA STAGE, ONE MORE EXTRA STAGE, ENCORE / PREMIUM ENCORE STAGE, EXTRA EXCLUSIVE,
     FINAL ROUND, Hidden Final Stage, …), tagged <small>EXTRA STAGE</small>, or inside a
     named EXTRA STAGE system ("ARC SCORE is … EXTRA STAGE system");
  2. song-page trivia sentences that say the song *is* a boss of a named version.
Each entry keeps its source sentence. The user's own additions / removals are stored
separately, so updating the list never overwrites them.
"""
from __future__ import annotations

import json
import re
import time

from . import net
from .composer import _TRACKNO, title_keys
from .sources import mediawiki as mw
from .textutil import norm, parse_date

STORE = net.app_dir() / "boss_all.json"
OLD_STORE = net.app_dir() / "boss_iidx.json"

# (key, display name, regex on a version title)
SERIES = [
    ("IIDX", "beatmania IIDX", r"beatmania IIDX"),
    ("DDR", "DanceDanceRevolution", r"DanceDanceRevolution|\bDDR\b|Dancing Stage"),
    ("popn", "pop'n music", r"pop'n music"),
    ("SDVX", "SOUND VOLTEX", r"SOUND VOLTEX"),
    ("GITADORA", "GITADORA / GuitarFreaks & DrumMania", r"GITADORA|GuitarFreaks|GUITARFREAKS|DrumMania|drummania"),
    ("jubeat", "jubeat", r"jubeat"),
    ("REFLEC", "REFLEC BEAT", r"REFLEC BEAT"),
    ("DANCERUSH", "DANCERUSH STARDOM", r"DANCERUSH"),
    ("NOSTALGIA", "NOSTALGIA", r"NOSTALGIA|ノスタルジア"),
    ("DANCEAROUND", "DANCE aROUND", r"DANCE aROUND|Dance aROUND"),
    ("POLARIS", "Polaris Chord", r"Polaris Chord|ポラリスコード"),
    ("bm", "beatmania (5-key)", r"^beatmania(?! IIDX)|beatmania III"),
    ("other", "Other BEMANI", r"Dance Maniax|KEYBOARDMANIA|ParaParaParadise|MÚSECA|BeatStream"),
]
SERIES_NAME = {k: n for k, n, _ in SERIES}


def series_of(title: str) -> str:
    for key, _name, pat in SERIES:
        if re.search(pat, title or "", re.I):
            return key
    return ""


# role label -> canonical role, first match wins (most specific first)
ROLES = [
    (r"ONE MORE EXTRA STAGE", "ONE MORE EXTRA STAGE"),
    (r"PREMIUM ENCORE", "PREMIUM ENCORE STAGE"),
    (r"ENCORE EXTRA STAGE", "ENCORE EXTRA STAGE"),
    (r"ENCORE STAGE|\bENCORE\b", "ENCORE STAGE"),
    (r"EXTRA EXCLUSIVE", "EXTRA EXCLUSIVE"),
    (r"EXTRA CHALLENGE", "EXTRA CHALLENGE"),
    (r"EXTRA ROUND", "EXTRA ROUND"),
    (r"FINAL ROUND", "FINAL ROUND"),
    (r"EXTRA RUSH", "EXTRA RUSH"),
    (r"EXTRA STAGE|^EXTRA$|^EXTRA\b", "EXTRA STAGE"),
    (r"LAST MUSIC", "LAST MUSIC"),
    (r"LAST STAGE", "LAST STAGE"),
    (r"HIDDEN FINAL", "HIDDEN FINAL STAGE"),
    (r"FINAL STAGE", "FINAL STAGE"),
    (r"(?:final|last|true|hidden|secret)\s+boss", "FINAL BOSS"),
    (r"\bboss(?:\s+song)?\b", "BOSS"),
]
ROLE_ORDER = ["EXTRA STAGE", "ONE MORE EXTRA STAGE", "EXTRA CHALLENGE", "ENCORE STAGE", "PREMIUM ENCORE STAGE",
              "ENCORE EXTRA STAGE", "EXTRA EXCLUSIVE", "EXTRA ROUND", "FINAL ROUND", "EXTRA RUSH", "LAST MUSIC",
              "LAST STAGE", "FINAL STAGE", "HIDDEN FINAL STAGE", "EVENT FINAL UNLOCK", "FINAL BOSS", "BOSS"]
ROLE_RANK = {lab: i for i, lab in enumerate(ROLE_ORDER)}
_BOSS_LABEL = re.compile(r"EXTRA STAGE|ONE MORE|ENCORE|EXTRA EXCLUSIVE|EXTRA CHALLENGE|EXTRA ROUND|FINAL ROUND|EXTRA RUSH|"
                         r"LAST MUSIC|LAST STAGE|HIDDEN FINAL|FINAL STAGE|^EXTRA$|\bboss\b", re.I)
_NOT_BOSS_LABEL = re.compile(r"national final|championship|\bKAC\b|arena|\bBPL\b|course|online battle|ranking|unlock", re.I)
_ROLE_WORDS = r"(?:ONE MORE EXTRA STAGE|PREMIUM ENCORE|ENCORE EXTRA STAGE|ENCORE STAGE|EXTRA EXCLUSIVE|EXTRA CHALLENGE|EXTRA ROUND|FINAL ROUND|EXTRA STAGE|LAST MUSIC|LAST STAGE|boss)"
SUBJECT = re.compile(r"\b(?:is|was|are|were|serves as|served as|acts as|acted as|appears as|appeared as|became|functions as)\b"
                     r"[^.]{0,60}?" + _ROLE_WORDS, re.I)
NOT_BOSS = re.compile(r"\b(?:unlock|unlocked|unlocking|required|requirement|condition|clear(?:ing)?|play(?:ing)? on)\b", re.I)
QUERIES = ['"ONE MORE EXTRA STAGE"', '"EXTRA STAGE"', '"Extra Stage" IIDX', '"EXTRA CHALLENGE"', '"ENCORE STAGE"',
           '"PREMIUM ENCORE"', '"ENCORE EXTRA STAGE"', '"EXTRA EXCLUSIVE"', '"FINAL ROUND"', '"EXTRA ROUND"',
           '"LAST MUSIC"', '"boss song"', '"final boss"', 'boss beatmania IIDX', '"Hidden Final"']


def _search_all(q: str, cap: int = 2000) -> list[str]:
    out, off = [], 0
    while off < cap:
        try:
            d = mw._api("remy", action="query", list="search", srsearch=q, srlimit=500, sroffset=off, srwhat="text")
        except Exception:
            break
        out += [x["title"] for x in d.get("query", {}).get("search", [])]
        if "continue" not in d:
            break
        off = d["continue"]["sroffset"]
    return out


def _role_of(label: str) -> str | None:
    return next((lab for pat, lab in ROLES if re.search(pat, label, re.I)), None)


def _label(raw: str) -> str:
    """Category text with colour templates unwrapped: {{span style color|white|BISTRO LANDING}} -> BISTRO LANDING."""
    prev = None
    while prev != raw:
        prev = raw
        raw = re.sub(r"\{\{\s*(?:span style color|font style|color)\s*\|(?:[^{}|]*\|)*([^{}|]*)\}\}", r"\1", raw, flags=re.I)
    return mw.clean(raw)


# ---------------------------------------------------------------- version pages

def _all_game_pages() -> list[str]:
    pages, cont = [], {}
    while True:
        d = mw._api("remy", action="query", list="allpages", apprefix="AC ", aplimit=500, **cont)
        pages += [p["title"] for p in d["query"]["allpages"]]
        if "continue" not in d:
            return pages
        cont = {"apcontinue": d["continue"]["apcontinue"]}


def _version_title(page: str, txt: str) -> str:
    m = re.search(r"DISPLAYTITLE:([^}]+)", txt) or re.search(r"^=\s*(.+?)\s*=\s*$", txt, re.M)
    v = mw.clean(m.group(1)) if m else page[3:]
    if page == "AC 1st style":
        v = "beatmania IIDX (1st style)"
    return v


def _release_date(txt: str) -> str:
    sec = txt.split("Release Information", 1)[-1][:1500] if "Release Information" in txt else txt[:3000]
    for m in re.finditer(r"[A-Z][a-z]+\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4}|\d{4}[-/.]\d{1,2}[-/.]\d{1,2}", sec):
        d = parse_date(m.group(0))
        if len(d) >= 7:
            return d
    return ""


def _song_cells(params: list[str]) -> tuple[str, str] | None:
    """(title cell, artist cell): the first parameter holding a wiki link is the title; the next one is the artist."""
    for i, p in enumerate(params):
        if "[[" in p and "=" not in p.split("[[", 1)[0]:
            artist = params[i + 1] if i + 1 < len(params) else ""
            return p, artist
    return None


def from_game_pages(log=lambda *_: None, progress=lambda d, t, m: None) -> tuple[list[dict], dict]:
    pages = _all_game_pages()
    items: list[dict] = []
    versions: dict[str, dict] = {}
    for i in range(0, len(pages), 40):
        chunk = pages[i:i + 40]
        texts = mw.get_wikitext("remy", chunk)
        progress(min(i + 40, len(pages)), len(pages), "Reading version pages")
        for page in chunk:
            txt = texts.get(page)
            if not txt:
                continue
            version = _version_title(page, txt)
            ser = series_of(version)
            if not ser:
                continue
            versions[version] = {"series": ser, "date": _release_date(txt), "page": page}
            systems = [mw.clean(m.group(1)).strip("' ") for m in re.finditer(
                r"(?:^|\n)\s*(?:''+)?([^\n']{3,40}?)(?:''+)?\s+is\s+(?:the\s+)?[^.\n]{0,80}?EXTRA STAGE (?:system|event)", txt)]
            cat, system, sys_colors = "", "", set()
            for _s, name, params in mw.iter_templates(txt):
                lname = name.lower()
                if "songlist category" in lname:
                    cat = _label(params[0]) if params else ""
                    bg = next((p.split("=", 1)[1] for p in params if p.strip().startswith("bg=")), "")
                    colors = set(re.findall(r"#[0-9a-fA-F]{3,6}", bg))
                    hit = next((s for s in systems if s and norm(s) in norm(cat)), "")
                    if hit:
                        system, sys_colors = hit, colors
                    elif system and not (colors & sys_colors or re.search(r"secret|one more", cat, re.I)):
                        system, sys_colors = "", set()
                    continue
                if not (lname.endswith("song") or lname.endswith("song2")) or lname.startswith("rs ") or len(params) < 2:
                    continue
                cells = _song_cells(params)
                if not cells:
                    continue
                cell, artist = cells
                tag = " ".join(re.findall(r"<small>(.*?)</small>", cell, re.I | re.S))
                label = ""
                if _BOSS_LABEL.search(tag):
                    label = tag
                elif _BOSS_LABEL.search(cat) and not _NOT_BOSS_LABEL.search(cat):
                    label = cat
                role = _role_of(label) if label else None
                event = ""
                if not role and system:
                    role, label, event = "EXTRA STAGE", f"{system} › {cat}" if cat != system else system, system
                if not role:
                    continue
                title_raw = re.split(r"<br\s*/?>", cell, flags=re.I)[0]
                title = mw.clean(title_raw)
                if not title:
                    continue
                items.append({"title": title, "page": mw.first_link_target(title_raw) or title, "version": version,
                              "series": ser, "role": role, "artist": mw.clean(artist, br=" "),
                              "sentence": f"Listed under “{mw.clean(label)}” on the {version} page.",
                              "event": event, "url": mw.page_url("remy", page), "source": "RemyWiki version page"})
    log(f"RemyWiki version pages: {len(versions)} versions, {len(items)} boss entries")
    return items, versions


# ---------------------------------------------------------------- song-page trivia

def _version_links(raw_line: str, versions: dict) -> list[tuple[str, str]]:
    out = []
    for m in mw._LINK.finditer(raw_line):
        target = m.group(1).strip()
        shown = mw.clean((m.group(2) or m.group(1)).strip())
        if target.startswith(("AC ", "CS ")) or series_of(shown):
            out.append((target, shown))
    return out


def _display_names(text: str, title: str) -> list[str]:
    names = [title]
    m = re.search(r"^=\s*(.+?)\s*=\s*$", text, re.M)
    if m:
        names.append(mw.clean(m.group(1)))
    return [norm(n) for n in names if norm(n)]


def _is_about_song(sent: str, names: list[str]) -> bool:
    m = re.match(r"(.{0,90}?)\b(?:is|was|are|were|serves as|served as|acts as|acted as|appears as|appeared as|became|functions as)\b", sent)
    if not m:
        return False
    subj = norm(m.group(1))
    if subj in ("it", "this song", "the song", "this", "this chart", "this remix"):
        return True
    return bool(subj) and any(n and (n in subj or subj in n) for n in names)


def extract(title: str, text: str, versions: dict) -> list[dict]:
    names = _display_names(text, title)
    by_page = {v["page"]: k for k, v in versions.items()}
    found = []
    for raw in text.splitlines():
        if not re.search(_ROLE_WORDS, raw, re.I):
            continue
        line = mw.clean(raw.lstrip("*: "), br=" ")
        links = _version_links(raw, versions)
        if not links:
            continue
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(぀-鿿])", line):
            sm = SUBJECT.search(sent)
            if not sm or NOT_BOSS.search(sm.group(0)) or not _is_about_song(sent, names):
                continue
            role = _role_of(sent)
            if not role:
                continue
            # the version must follow the role closely: "… ENCORE STAGE of GITADORA X", not "… since Y, back in GITADORA X"
            rm = re.search(_ROLE_WORDS, sent, re.I)
            pick = None
            for l in sorted(links, key=lambda l: -len(l[1])):
                pos = sent.find(l[1], rm.end() if rm else 0)
                if pos < 0:
                    continue
                gap = sent[rm.end():pos] if rm else ""
                if len(gap) <= 60 and not re.search(r"\b(?:since|back in|like|unlike|after|before|than|following)\b", gap, re.I):
                    if pick is None or pos < pick[0]:
                        pick = (pos, l)
            if not pick:
                continue
            target, shown = pick[1]
            version = by_page.get(target) or shown
            if target == "AC 1st style":
                version = "beatmania IIDX (1st style)"
            ser = (versions.get(version) or {}).get("series") or series_of(version)
            rest = re.sub(SERIES[[k for k, _n, _p in SERIES].index(ser)][2], "", version, flags=re.I) if ser else ""
            if not ser or not re.sub(r"(?i)series|[\s'’s]", "", rest):
                continue  # "the beatmania IIDX series": no specific version
            found.append({"title": title, "version": version, "series": ser, "role": role, "sentence": sent.strip()})
    uniq = {}
    for f in found:
        uniq.setdefault((f["version"], f["role"]), f)
    return list(uniq.values())


def _base_version(v: str, bases: list[str]) -> str:
    for b in sorted(bases, key=len, reverse=True):
        if v.startswith(b):
            return b
    return v


# ---------------------------------------------------------------- BEMANIWiki: event final unlocks
# For series without EXTRA STAGE (SDVX, jubeat, NOSTALGIA, DANCE aROUND, Polaris Chord) a "boss" is the
# song an unlock event ends with. BEMANIWiki's per-song commentary says so explicitly:
#   Bl∞min'  ・「暁光の翼篇」最終解禁曲。       Crackpot Evangelist ・LIGHT CHAT(常設)の最終解禁曲。
EVENT_SERIES = ("SDVX", "jubeat", "NOSTALGIA", "DANCEAROUND", "POLARIS")
_FINAL = re.compile(r"最終解禁(?:曲|楽曲)?")
# skip: history / other games ("当時", "移植元", "初出", "Qubell以降"), negation ("ではない"), medleys ("…から選ばれ")
_HISTORY = re.compile(r"当時|元々|移植元|原曲|以前|以降|かつて|だった|初出|移行済|まで「|ではな|でない|候補|と思われ|から選ば|各弾")
_EVENT_NAME = re.compile(r"「([^」]{1,50})」[^。「]{0,14}最終解禁|([A-Za-z][\w '&\-]{1,40}?)\s*(?:\([^)]*\))?\s*(?:の)?\s*最終解禁")


def from_bemaniwiki_finals(log=lambda *_: None, progress=lambda d, t, m: None) -> list[dict]:
    from bs4 import BeautifulSoup

    from .sources import bemaniwiki as bw
    pages = [p for p in dict.fromkeys(bw.search("最終解禁"))
             if series_of(p.split("/")[0]) in EVENT_SERIES and "雑記" in p]
    other_series = {k: pat for k, _n, pat in SERIES}
    items = []
    for i, p in enumerate(pages, 1):
        progress(i, len(pages), "Reading BEMANIWiki notes")
        try:
            html = net.fetch(bw.BASE, params={"cmd": "read", "page": p}, browser=True)
        except Exception:
            continue
        body = BeautifulSoup(html, "lxml").select_one("#body")
        if not body:
            continue
        version = p.split("/")[0]
        ser = series_of(version)
        for li in body.select("li"):
            strong = li.find("strong", recursive=False)
            if not strong:
                continue
            title = strong.get_text(" ", strip=True)
            head = "".join(t for t in li.contents if isinstance(t, str)).strip()
            artist = re.sub(r"^\s*/\s*", "", head).strip()
            for c in li.select("ul li"):
                own = c.find(string=True, recursive=False) or ""
                text = (c.get_text(" ", strip=True) if not c.find("ul") else own).strip()
                for sent in re.split(r"(?<=。)", text):
                    if not _FINAL.search(sent) or _HISTORY.search(sent):
                        continue
                    if any(k != ser and re.search(pat, sent, re.I) for k, pat in other_series.items()):
                        continue  # talks about another game
                    m = _EVENT_NAME.search(sent)
                    event = (m.group(1) or m.group(2) or "").strip() if m else ""
                    items.append({"title": title, "page": title, "version": version, "series": ser,
                                  "role": "EVENT FINAL UNLOCK", "artist": artist, "event": event,
                                  "sentence": sent.strip()[:200], "url": bw.page_url(p), "source": "BEMANIWiki"})
                    break
    uniq = {}
    for it in items:
        uniq.setdefault((norm(it["title"]), it["version"]), it)
    log(f"BEMANIWiki: {len(uniq)} event final unlocks in {len(pages)} pages")
    return list(uniq.values())


# ---------------------------------------------------------------- build / store

def build(log=lambda *_: None, progress=lambda d, t, m: None) -> dict:
    game_items, versions = from_game_pages(log, progress)
    pages: dict[str, str] = {}
    for q in QUERIES:
        hits = _search_all(q)
        log(f"RemyWiki search {q}: {len(hits)} pages")
        for h in hits:
            pages.setdefault(h, q)
    titles = [t for t in pages if not re.match(r"(?:AC|CS|Category|File|Template|User)\b", t)]
    trivia = []
    for i in range(0, len(titles), 40):
        chunk = titles[i:i + 40]
        texts = mw.get_wikitext("remy", chunk)
        for t in chunk:
            txt = texts.get(t)
            if not txt or "Song Information" not in txt:
                continue
            facts = extract(t, txt, versions)
            if facts:
                info = mw.parse_song_page(txt)
                for f in facts:
                    trivia.append({**f, "artist": info["artist"], "url": mw.page_url("remy", t), "page": t, "source": "RemyWiki trivia"})
        progress(min(i + 40, len(titles)), len(titles), "Reading song pages")
    bases = list(versions)
    merged: dict[tuple, dict] = {}
    for g in game_items:
        merged.setdefault((norm(g["page"]) or norm(g["title"]), g["version"], g["role"]), g)
    for t in trivia:
        base = _base_version(t["version"], bases)
        if base != t["version"]:
            t["event"] = t["version"][len(base):].strip(" '’s")
            t["version"] = base
        k = (norm(t["page"]), t["version"], t["role"])
        same = [m for m in merged if m[0] in (k[0], norm(t["title"])) and m[1] == k[1]]
        if same:
            merged[same[0]].setdefault("sentence2", t["sentence"])
            continue
        merged[k] = t
    # BEMANIWiki "ボス曲" notes mostly describe bosses of *other* games, so they are not used; for series
    # without EXTRA STAGE the event final unlocks stand in for bosses.
    for b in from_bemaniwiki_finals(log, progress):
        merged.setdefault((norm(b["title"]), b["version"], b["role"]), b)
    items = list(merged.values())
    for it in items:
        v = versions.get(it["version"]) or {}
        it["date"] = v.get("date", "")
        it.setdefault("series", v.get("series") or series_of(it["version"]))
    data = load()
    data.update(built=time.strftime("%Y-%m-%d %H:%M"), items=items,
                versions={k: {"series": v["series"], "date": v["date"]} for k, v in versions.items()})
    save(data)
    by = {}
    for it in items:
        by[it["series"]] = by.get(it["series"], 0) + 1
    log("Boss list: " + ", ".join(f"{SERIES_NAME.get(k, k)} {n}" for k, n in sorted(by.items(), key=lambda kv: -kv[1])))
    return data


def load() -> dict:
    try:
        return json.loads(STORE.read_text("utf-8"))
    except Exception:
        pass
    data = {"built": "", "items": [], "added": [], "removed": [], "versions": {}}
    try:  # carry the user's own edits over from the IIDX-only list
        old = json.loads(OLD_STORE.read_text("utf-8"))
        data["added"] = [{**a, "series": a.get("series", "IIDX")} for a in old.get("added", [])]
        data["removed"] = old.get("removed", [])
    except Exception:
        pass
    return data


def save(data: dict) -> None:
    STORE.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")


def entries(data: dict | None = None) -> list[dict]:
    data = data or load()
    removed = {(r["title"], r["version"], r["role"]) for r in data.get("removed", [])}
    out = [x for x in data.get("items", []) if (x["title"], x["version"], x["role"]) not in removed]
    vers = data.get("versions", {})
    for a in data.get("added", []):
        v = vers.get(a["version"]) or {}
        out.append({**a, "source": "You", "series": a.get("series") or v.get("series") or series_of(a["version"]) or "other",
                    "date": v.get("date", "")})
    return out


def version_order(v: str, date: str = ""):
    """Release date when known; otherwise the number in the version name."""
    if date:
        return (0, date, v)
    m = re.search(r"\b(\d+)(?:st|nd|rd|th)?\b", v)
    return (1, f"{int(m.group(1)):04d}" if m else "9999", v)


def match_library(rows: list[dict], items: list[dict]) -> list[dict]:
    """Library tracks that are boss songs. Title must match; artist confirms; variants (remixes) are 'check'."""
    by_key: dict[str, list[dict]] = {}
    for it in items:
        for k in title_keys(it["title"]):
            by_key.setdefault(k, []).append(it)
    out = []
    for r in rows:
        cands = None
        for k in title_keys(r["title"]):
            if k in by_key:
                cands = by_key[k]
                break
        if not cands:
            continue
        key_len = len(norm(cands[0]["title"]).replace(" ", ""))
        credit = norm(" ".join([r["artist"] or "", r["composer"] or "", r["albumartist"] or ""]))
        art_ok = False
        for c in cands:
            a = norm(c.get("artist") or "")
            if a and (a in credit or any(tok in credit.split() for tok in a.split() if len(tok) > 3)):
                art_ok = True
                break
        if key_len <= 3 and not art_ok:
            continue  # "A", "V", "AA": need the artist too
        own = {norm(r["title"]), norm(_TRACKNO.sub("", r["title"] or ""))}
        exact = any(norm(c["title"]) in own for c in cands)
        conf = ("sure" if art_ok else "likely") if exact else "check"
        for c in cands:
            out.append({**r, "confidence": conf, "boss_version": c["version"], "boss_role": c["role"],
                        "boss_series": c.get("series", ""), "boss_date": c.get("date", ""),
                        "boss_artist": c.get("artist", ""), "sentence": c.get("sentence", ""), "boss_url": c.get("url", ""),
                        "boss_title": c["title"], "event": c.get("event", ""), "page": c.get("page", "")})
    out.sort(key=lambda x: (x["boss_series"], version_order(x["boss_version"], x["boss_date"]),
                            ROLE_RANK.get(x["boss_role"], 99), norm(x["title"])))
    return out
