"""beatmania IIDX boss-song list, compiled from RemyWiki song pages.

RemyWiki has no single boss list: the facts live in each song's Trivia
("X is the ONE MORE EXTRA STAGE of beatmania IIDX 7th style."). We full-text
search a few phrasings, read every song page found, and keep sentences that say
the song *is* an IIDX boss. Each entry keeps its source sentence so it can be
checked, and the user's own additions / removals are stored separately so a
refresh never overwrites them.
"""
from __future__ import annotations

import json
import re
import time

from . import net
from .composer import _TRACKNO, title_keys
from .sources import mediawiki as mw
from .textutil import norm

STORE = net.app_dir() / "boss_iidx.json"
QUERIES = ['"ONE MORE EXTRA STAGE"', '"EXTRA STAGE" beatmania IIDX', '"Extra Stage" IIDX',
           '"EXTRA CHALLENGE"', 'boss beatmania IIDX', '"final boss" IIDX', '"LAST STAGE" IIDX']
ROLES = [  # (regex, label) — first match wins
    (r"ONE MORE EXTRA STAGE", "ONE MORE EXTRA STAGE"),
    (r"EXTRA CHALLENGE", "EXTRA CHALLENGE"),
    (r"EXTRA STAGE", "EXTRA STAGE"),
    (r"LAST STAGE", "LAST STAGE"),
    (r"(?:final|last|true|hidden|secret)\s+boss", "FINAL BOSS"),
    (r"\bboss(?:\s+song)?\b", "BOSS"),
]
SUBJECT = re.compile(r"\b(?:is|was|are|were|serves as|served as|acts as|acted as|appears as|appeared as|became|functions as)\b"
                     r"[^.]{0,60}?(?:ONE MORE EXTRA STAGE|EXTRA CHALLENGE|EXTRA STAGE|LAST STAGE|boss)", re.I)
NOT_BOSS = re.compile(r"\b(?:unlock|unlocked|unlocking|required|requirement|condition|clear(?:ing)?|play(?:ing)? on)\b", re.I)


def _search_all(q: str, cap: int = 1500) -> list[str]:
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


def _versions(raw_line: str) -> list[tuple[str, str]]:
    """(link target, shown text) of IIDX version links in the raw wikitext line, in order."""
    out = []
    for m in mw._LINK.finditer(raw_line):
        shown = mw.clean((m.group(2) or m.group(1)).strip())
        if re.match(r"beatmania IIDX", shown, re.I):
            out.append((m.group(1).strip(), shown))
    return out


def _display_title(text: str, title: str) -> list[str]:
    names = [title]
    m = re.search(r"^=\s*(.+?)\s*=\s*$", text, re.M)
    if m:
        names.append(mw.clean(m.group(1)))
    return [norm(n) for n in names if norm(n)]


def _is_about_song(sent: str, names: list[str]) -> bool:
    """The sentence's subject (text before 'is/was/…') must be the song itself."""
    m = re.match(r"(.{0,90}?)\b(?:is|was|are|were|serves as|served as|acts as|acted as|appears as|appeared as|became|functions as)\b", sent)
    if not m:
        return False
    subj = norm(m.group(1))
    if subj in ("it", "this song", "the song", "this", "this chart", "this remix"):
        return True
    return any(n and (n in subj or subj in n) for n in names) and len(subj) > 0


def extract(title: str, text: str) -> list[dict]:
    """Boss facts in one song page."""
    names = _display_title(text, title)
    found = []
    for raw in text.splitlines():
        if not re.search(r"EXTRA|boss|LAST STAGE", raw, re.I):
            continue
        line = mw.clean(raw.lstrip("*: "), br=" ")
        if "IIDX" not in line:
            continue
        links = _versions(raw)
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(぀-鿿])", line):
            if "IIDX" not in sent or not SUBJECT.search(sent):
                continue
            if NOT_BOSS.search(SUBJECT.search(sent).group(0)) or not _is_about_song(sent, names):
                continue
            role = next((lab for pat, lab in ROLES if re.search(pat, sent, re.I)), None)
            if not role:
                continue
            # the version actually named in this sentence; longest first ("… 16 EMPRESS" over "beatmania IIDX")
            here = sorted([l for l in links if l[1] in sent], key=lambda l: -len(l[1]))
            if here:
                target, version = here[0]
            else:
                m = re.search(r"beatmania IIDX(?:\s+\d+)?(?:\s+[^\s.,;()]+){0,4}?(?=\s+(?:on|in|from|and|for|as|It)\b|[.,;)']|$)", sent)
                target, version = "", (m.group(0).strip() if m else "")
            if target == "AC 1st style" or re.fullmatch(r"beatmania IIDX", version or "") and "1st" in sent:
                version = "beatmania IIDX (1st style)"
            if not re.search(r"\d|style|substream|\(1st", version or ""):
                continue  # "the beatmania IIDX series", no specific version
            found.append({"title": title, "version": version, "role": role, "sentence": sent.strip()})
    # one entry per (version, role)
    uniq = {}
    for f in found:
        uniq.setdefault((f["version"], f["role"]), f)
    return list(uniq.values())


# RemyWiki pages of every arcade beatmania IIDX version, in release order.
IIDX_GAMES = ["AC 1st style", "AC substream", "AC 2nd style", "AC 3rd style", "AC 4th style", "AC 5th style",
              "AC 6th style", "AC 7th style", "AC 8th style", "AC 9th style", "AC 10th style", "AC IIDX RED",
              "AC HAPPY SKY", "AC DistorteD", "AC GOLD", "AC DJ TROOPERS", "AC EMPRESS", "AC SIRIUS",
              "AC Resort Anthem", "AC Lincle", "AC tricoro", "AC SPADA", "AC PENDUAL", "AC copula", "AC SINOBUZ",
              "AC CANNON BALLERS", "AC Rootage", "AC HEROIC VERSE", "AC BISTROVER", "AC CastHour", "AC RESIDENT",
              "AC EPOLIS", "AC Pinky Crush", "AC Sparkle Shower"]
_BOSS_LABEL = re.compile(r"ONE MORE EXTRA STAGE|EXTRA CHALLENGE|EXTRA STAGE|LAST STAGE|\bboss\b", re.I)


def _label(raw: str) -> str:
    """Category text with colour templates unwrapped: {{span style color|white|BISTRO LANDING}} -> BISTRO LANDING."""
    prev = None
    while prev != raw:
        prev = raw
        raw = re.sub(r"\{\{\s*(?:span style color|font style|color)\s*\|(?:[^{}|]*\|)*([^{}|]*)\}\}", r"\1", raw, flags=re.I)
    return mw.clean(raw)


def _role_of(label: str) -> str | None:
    return next((lab for pat, lab in ROLES if re.search(pat, label, re.I)), None)


def from_game_pages(log=lambda *_: None) -> list[dict]:
    """Songs listed under an EXTRA / ONE MORE EXTRA category, or tagged <small>EXTRA STAGE</small>, on each version page."""
    texts = mw.get_wikitext("remy", IIDX_GAMES)
    items = []
    for page in IIDX_GAMES:
        txt = texts.get(page)
        if not txt:
            log(f"RemyWiki: {page} not found")
            continue
        h = re.search(r"^=\s*(.+?)\s*=\s*$", txt, re.M)
        version = mw.clean(h.group(1)) if h else page[3:]
        if page == "AC 1st style":
            version = "beatmania IIDX (1st style)"
        # newer versions name their EXTRA STAGE event: "''ARC SCORE'' is beatmania IIDX 26 Rootage's EXTRA STAGE system"
        systems = [mw.clean(m.group(1)).strip("' ") for m in re.finditer(
            r"(?:^|\n)\s*(?:''+)?([^\n']{3,40}?)(?:''+)?\s+is\s+(?:the\s+)?(?:\[\[[^\]]*\]\]|beatmania IIDX)[^.\n]{0,60}?EXTRA STAGE (?:system|event)",
            txt)]
        cat, system, sys_colors = "", "", set()
        for _s, name, params in mw.iter_templates(txt):
            lname = name.lower()
            if lname.startswith("iidx songlist category"):
                cat = _label(params[0]) if params else ""
                bg = next((p.split("=", 1)[1] for p in params if p.strip().startswith("bg=")), "")
                colors = set(re.findall(r"#[0-9a-fA-F]{3,6}", bg))
                hit = next((s for s in systems if s and norm(s) in norm(cat)), "")
                if hit:
                    system, sys_colors = hit, colors
                elif system and not (colors & sys_colors or re.search(r"secret|one more", cat, re.I)):
                    system, sys_colors = "", set()
                continue
            if not lname.startswith("iidx song") or len(params) < 3:
                continue
            cell = params[1]
            tag = " ".join(re.findall(r"<small>(.*?)</small>", cell, re.I | re.S))
            label = tag if _BOSS_LABEL.search(tag) else (cat if _BOSS_LABEL.search(cat) else "")
            role = _role_of(label) if label else None
            event = ""
            if not role and system:
                role, label, event = "EXTRA STAGE", f"{system} › {cat}" if cat != system else system, system
            if not role:
                continue
            title_raw = re.split(r"<br\s*/?>", cell, flags=re.I)[0]
            items.append({"title": mw.clean(title_raw), "page": mw.first_link_target(title_raw) or mw.clean(title_raw),
                          "version": version, "role": role, "artist": mw.clean(params[2], br=" "),
                          "sentence": f"Listed under “{mw.clean(label)}” on the {version} page.",
                          "event": event, "url": mw.page_url("remy", page), "source": "RemyWiki game page"})
    log(f"RemyWiki game pages: {len(items)} EXTRA / ONE MORE EXTRA entries")
    return items


def _base_version(v: str, bases: list[str]) -> str:
    for b in sorted(bases, key=len, reverse=True):
        if v.startswith(b):
            return b
    return v


def build(log=lambda *_: None, progress=lambda d, t, m: None) -> dict:
    game_items = from_game_pages(log)
    pages: dict[str, str] = {}
    for q in QUERIES:
        hits = _search_all(q)
        log(f"RemyWiki search {q}: {len(hits)} pages")
        for h in hits:
            pages.setdefault(h, q)
    titles = [t for t in pages if not re.match(r"(?:AC|CS|Category|File|Template|User)\b", t)]
    items = []
    for i in range(0, len(titles), 40):
        chunk = titles[i:i + 40]
        texts = mw.get_wikitext("remy", chunk)
        for t in chunk:
            txt = texts.get(t)
            if not txt or "Song Information" not in txt:
                continue  # song pages only
            facts = extract(t, txt)
            if facts:
                info = mw.parse_song_page(txt)
                for f in facts:
                    items.append({**f, "artist": info["artist"], "url": mw.page_url("remy", t), "source": "RemyWiki"})
        progress(min(i + 40, len(titles)), len(titles), "Reading song pages")
    # merge: game-page lists first; trivia adds what they miss (event / map bosses, etc.)
    bases = sorted({g["version"] for g in game_items})
    merged: dict[tuple, dict] = {}
    for g in game_items:
        merged.setdefault((norm(g["page"]) or norm(g["title"]), g["version"], g["role"]), g)
    for t in items:
        base = _base_version(t["version"], bases)
        if base != t["version"]:
            t["event"] = t["version"][len(base):].strip(" '’s")
            t["version"] = base
        k = (norm(t["title"]), t["version"], t["role"])
        same_song = [m for m in merged if m[0] == k[0] and m[1] == k[1]]
        if same_song:  # already listed for this version: keep the sentence as extra detail
            merged[same_song[0]].setdefault("sentence2", t["sentence"])
            continue
        merged[k] = t
    items = list(merged.values())
    data = load()
    data.update(built=time.strftime("%Y-%m-%d %H:%M"), items=items)
    save(data)
    log(f"IIDX boss list: {len(items)} entries from {len({x['title'] for x in items})} songs")
    return data


def load() -> dict:
    try:
        return json.loads(STORE.read_text("utf-8"))
    except Exception:
        return {"built": "", "items": [], "added": [], "removed": []}


def save(data: dict) -> None:
    STORE.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")


def entries(data: dict | None = None) -> list[dict]:
    data = data or load()
    removed = {(r["title"], r["version"], r["role"]) for r in data.get("removed", [])}
    out = [x for x in data.get("items", []) if (x["title"], x["version"], x["role"]) not in removed]
    out += [{**x, "source": "You"} for x in data.get("added", [])]
    return out


def match_library(rows: list[dict], items: list[dict]) -> list[dict]:
    """Library tracks that are boss songs. Title must match; artist confirms."""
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
        # exact title (ignoring a leading track number) = the boss song; a "-xxx Remix-" / "(Long ver.)" variant = check
        own = {norm(r["title"]), norm(_TRACKNO.sub("", r["title"] or ""))}
        exact = any(norm(c["title"]) in own for c in cands)
        conf = ("sure" if art_ok else "likely") if exact else "check"
        for c in cands:
            out.append({**r, "confidence": conf, "boss_version": c["version"], "boss_role": c["role"],
                        "boss_artist": c.get("artist", ""), "sentence": c.get("sentence", ""), "boss_url": c.get("url", ""),
                        "boss_title": c["title"], "event": c.get("event", "")})
    out.sort(key=lambda x: (version_order(x["boss_version"]), ROLE_RANK.get(x["boss_role"], 9), norm(x["title"])))
    return out


ROLE_RANK = {"EXTRA STAGE": 0, "ONE MORE EXTRA STAGE": 1, "EXTRA CHALLENGE": 2, "LAST STAGE": 3, "FINAL BOSS": 4, "BOSS": 5}


def version_order(v: str):
    """beatmania IIDX (1st style) < substream < 2nd … 9th style < 10th style < 11 IIDX RED < … 33."""
    m = re.search(r"IIDX\s+(\d+)\s", v + " ")
    if m:
        return (int(m.group(1)), 0, v)
    m = re.search(r"(\d+)(?:st|nd|rd|th) style", v)
    if m:
        return (int(m.group(1)), 0, v)
    if "substream" in v:
        return (1, 1, v)
    return (1 if "1st" in v else 0, 0, v)
