"""Song series ("Constellation of Orion", DDR "MAX", "PARANOiA", RoughSketch "Fairy Tale", …).

Catalog = (1) RemyWiki navbox templates (a collapsible table whose title says
"… song series", listing the member songs) + (2) song pages saying
"X is part of the Y song series". Built once, cached, refreshable.

Deep check = read the RemyWiki page of every song in a result list (40 per request,
cached) and report which series each belongs to, plus first appearance / BPM / genre.
"""
from __future__ import annotations

import json
import re
import time

from . import net
from .composer import _TRACKNO, title_keys
from .sources import mediawiki as mw
from .textutil import norm

STORE = net.app_dir() / "series.json"
# the name may hold dots ("D.J.Amuro's RENAISSANCE") but never crosses a sentence end (". ")
_PART_OF = re.compile(r"\b(?:is|was|are)\s+(?:also\s+)?(?:a\s+)?part of (?:the\s+)?((?:[^.]|\.(?!\s)){1,70}?)\s+(?:song\s+)?series\b", re.I)


def _all_templates() -> list[str]:
    out, cont = [], {}
    while True:
        d = mw._api("remy", action="query", list="allpages", apnamespace=10, aplimit=500, **cont)
        out += [p["title"] for p in d["query"]["allpages"]]
        if "continue" not in d:
            return out
        cont = {"apcontinue": d["continue"]["apcontinue"]}


def _clean_name(s: str) -> str:
    s = mw.clean(s)
    s = re.sub(r"[\"“”]", "", s).strip(" '")
    s = re.sub(r"\s+song series$|\s+series$", "", s, flags=re.I)
    return re.sub(r"\s+", " ", s).strip()


def parse_navbox(title: str, text: str) -> dict | None:
    if "collapsible" not in text:
        return None
    head = re.search(r"^!.*?\|\s*'''(.+?)'''", text, re.M) or re.search(r"'''(.+?)'''", text)
    if not head:
        return None
    name_raw = head.group(1)
    if not re.search(r"series", mw.clean(name_raw), re.I):
        return None
    members, group = [], ""
    for line in text.splitlines():
        g = re.match(r"\|\s*align=.*?\|\s*'''(.+?)'''\s*$", line)
        if g:
            group = mw.clean(g.group(1))
            continue
        for m in mw._LINK.finditer(line):
            target = m.group(1).strip()
            if re.match(r"(?:File|Image|Category|Template):", target, re.I) or line.lstrip().startswith("!"):
                continue
            members.append({"page": target, "title": mw.clean(m.group(2) or target), "group": group})
    if len(members) < 2:
        return None
    return {"name": _clean_name(name_raw), "source": "navbox", "template": title,
            "url": mw.page_url("remy", title), "members": members}


def build(log=lambda *_: None, progress=lambda d, t, m: None) -> dict:
    series: dict[str, dict] = {}
    tmpls = _all_templates()
    for i in range(0, len(tmpls), 40):
        chunk = tmpls[i:i + 40]
        texts = mw.get_wikitext("remy", chunk)
        for t in chunk:
            s = parse_navbox(t, texts.get(t) or "")
            if s:
                series.setdefault(norm(s["name"]), s)
        progress(min(i + 40, len(tmpls)), len(tmpls), "Reading series boxes")
    log(f"Series boxes: {len(series)}")
    # sentences: "X is part of Yvya's "Constellation of Orion" song series"
    from .boss import _search_all
    pages = _search_all('"song series"', cap=5000) + _search_all('"part of the" series', cap=3000)
    pages = [p for p in dict.fromkeys(pages) if not re.match(r"(?:AC|CS|Template|Category|File|User)\b", p)]
    for i in range(0, len(pages), 40):
        chunk = pages[i:i + 40]
        texts = mw.get_wikitext("remy", chunk)
        for t in chunk:
            txt = texts.get(t) or ""
            if "Song Information" not in txt:
                continue
            for line in txt.splitlines():
                m = _PART_OF.search(mw.clean(line))
                if not m:
                    continue
                name = _clean_name(m.group(1))
                if not name or len(name) > 60:
                    continue
                k = norm(name)
                # attach to an existing navbox series of the same name ("PARANOiA" / "PARANOiA song series")
                hit = next((s for kk, s in series.items() if kk == k or kk.endswith(" " + k) or k.endswith(" " + kk)), None)
                s = hit or series.setdefault(k, {"name": name, "source": "trivia", "template": "", "url": "", "members": []})
                if all(norm(x["page"]) != norm(t) for x in s["members"]):
                    s["members"].append({"page": t, "title": t, "group": ""})
        progress(min(i + 40, len(pages)), len(pages), "Reading song pages")
    # sentence-only names need two members and a real name ("is part of the 2000 series" is noise)
    out = sorted((s for s in series.values()
                  if s["source"] == "navbox" or (len(s["members"]) >= 2 and len(norm(s["name"]).replace(" ", "")) >= 3
                                                 and norm(s["name"]) not in {"arcade", "console", "classic", "remix", "bemani"})),
                 key=lambda s: norm(s["name"]))
    data = {"built": time.strftime("%Y-%m-%d %H:%M"), "series": out}
    STORE.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    log(f"Song series: {len(out)} ({sum(1 for s in out if s['source'] == 'navbox')} from series boxes)")
    return data


def load() -> dict:
    try:
        return json.loads(STORE.read_text("utf-8"))
    except Exception:
        return {"built": "", "series": []}


def match_library(rows: list[dict], series: dict) -> list[dict]:
    """Library files that are members of one series. Exact title = sure, remix / variant title = check."""
    by_key: dict[str, dict] = {}
    for m in series["members"]:
        for name in (m["title"], m["page"]):
            for k in title_keys(name):
                by_key.setdefault(k, m)
    out = []
    for r in rows:
        mem = None
        for k in title_keys(r["title"]):
            if k in by_key and len(k.replace(" ", "")) >= 3:
                mem = by_key[k]
                break
        if not mem:
            continue
        own = {norm(r["title"]), norm(_TRACKNO.sub("", r["title"] or ""))}
        exact = norm(mem["title"]) in own or norm(mem["page"]) in own
        out.append({**r, "confidence": "sure" if exact else "check", "series_name": series["name"],
                    "series_group": mem.get("group", ""), "page": mem["page"],
                    "reason": f"{mem.get('group') or 'member'} of {series['name']}" + ("" if exact else " · variant title")})
    order = {norm(m["page"]): i for i, m in enumerate(series["members"])}
    out.sort(key=lambda x: (x["confidence"] != "sure", order.get(norm(x["page"]), 999), norm(x["title"])))
    return out


# ---------------------------------------------------------------- deep check

def deep_check(rows: list[dict], log=lambda *_: None, progress=lambda d, t, m: None) -> dict[str, dict]:
    """Read the RemyWiki page of each result's song. Returns {path: {series:[...], first_game, bpm, genre, page}}."""
    catalog = load()["series"]
    member_of: dict[str, list[str]] = {}
    for s in catalog:
        for m in s["members"]:
            member_of.setdefault(norm(m["page"]), []).append(s["name"])
            member_of.setdefault(norm(m["title"]), []).append(s["name"])
    navbox_name = {s["template"].split(":", 1)[-1]: s["name"] for s in catalog if s.get("template")}
    # one page lookup per distinct song: the page we already know, else the title (redirects are followed)
    want: dict[str, str] = {}
    for r in rows:
        page = r.get("page") or _TRACKNO.sub("", r["title"] or "").strip()
        want[r["path"]] = page
    pages = list(dict.fromkeys(want.values()))
    texts: dict[str, str] = {}
    for i in range(0, len(pages), 40):
        texts.update(mw.get_wikitext("remy", pages[i:i + 40]))
        progress(min(i + 40, len(pages)), len(pages), "Reading song pages")
    out: dict[str, dict] = {}
    found_pages = set()
    for path, page in want.items():
        txt = texts.get(page)
        info = {"page": page, "series": [], "first_game": "", "bpm": "", "genre": "", "found": bool(txt)}
        names = list(member_of.get(norm(page), []))
        if txt and "Song Information" in txt:
            found_pages.add(page)
            for _s, name, _p in mw.iter_templates(txt):
                if name in navbox_name:
                    names.append(navbox_name[name])
            for line in txt.splitlines():
                m = _PART_OF.search(mw.clean(line))
                if m and len(_clean_name(m.group(1))) <= 60:
                    names.append(_clean_name(m.group(1)))
            fm = re.search(r"First Music Game Appearance:\s*(.+?)(?:<br|\n)", txt)
            info["first_game"] = mw.clean(fm.group(1)) if fm else ""
            si = mw.parse_song_page(txt)
            info["bpm"], info["genre"] = si.get("bpm", ""), si.get("genre", "")
        info["series"] = list(dict.fromkeys(n for n in names if n))
        out[path] = info
    log(f"Deep check: {len(found_pages)} of {len(pages)} songs found on RemyWiki")
    return out
