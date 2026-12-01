"""Hunt pipeline: query sources, score candidates against the local album, build proposals."""
from __future__ import annotations

from collections import defaultdict

from .sources import bemaniwiki, discogs, mediawiki, websearch
from .textutil import norm, ratio

GOOD_ENOUGH = 0.62
# Ticked by default in the review. genre / composer / comment are offered but opt-in.
DEFAULT_FIELDS = ["title", "artist", "album", "albumartist", "tracknumber", "discnumber",
                  "date", "catalog", "label"]


def _reference_set(album: dict) -> list[dict]:
    by = defaultdict(list)
    for t in album["tracks"]:
        by[t["set"]].append(t)
    if not by:
        return []
    return by["."] if "." in by else max(by.values(), key=len)


def score_candidate(cand: dict, album: dict) -> float:
    s = album["summary"]
    ref = _reference_set(album)
    local_titles = [t["guess_title"] for t in ref]
    ctitles = [t["title"] for t in cand["tracks"]]
    title_s = ratio(cand.get("title"), s["query_album"]) if s["query_album"] else 0.4
    artist_s = ratio(cand.get("artist"), s["query_artist"]) if s["query_artist"] and cand.get("artist") else 0.4
    if ctitles and local_titles:
        hits = sum(1 for lt in local_titles if max((ratio(lt, ct) for ct in ctitles), default=0) >= 0.75)
        overlap = hits / len(local_titles)
        count_s = 1 - abs(len(ctitles) - len(local_titles)) / max(len(ctitles), len(local_titles))
    else:
        overlap, count_s = 0.0, 0.0
    if cand.get("partial"):
        return round(0.25 * overlap, 3)
    if not local_titles:  # nothing local to compare: trust the title
        return round(0.8 * title_s + 0.2 * artist_s, 3)
    return round(0.28 * title_s + 0.10 * artist_s + 0.47 * overlap + 0.15 * count_s, 3)


class Hunter:
    def __init__(self, emit=lambda ev: None):
        self.emit = emit
        self.candidates: dict[str, dict] = {}
        self.refs: list[dict] = []

    # -------------------------------------------------------------- logging
    def log(self, msg: str, stage: str = "", state: str = "info"):
        self.emit({"type": "log", "msg": msg, "stage": stage, "state": state})

    def stage(self, stage: str, state: str, detail: str = ""):
        self.emit({"type": "stage", "stage": stage, "state": state, "detail": detail})

    def _add(self, cands: list[dict], album: dict):
        for c in cands:
            c["score"] = score_candidate(c, album)
            cid = f"{c['source_key']}:{c['page']}:{c['title']}:{c.get('catalog', '')}"
            c["id"] = cid
            if cid not in self.candidates or self.candidates[cid]["score"] < c["score"]:
                self.candidates[cid] = c

    def best(self) -> dict | None:
        full = [c for c in self.candidates.values() if not c.get("partial")]
        return max(full, key=lambda c: c["score"], default=None)

    # -------------------------------------------------------------- pipeline
    def run(self, album: dict, deep: bool = False, query_album: str = "", query_artist: str = "") -> dict:
        s = album["summary"]
        qa = (query_album or s["query_album"] or album["name"]).strip()
        qr = (query_artist or s["query_artist"] or "").strip()
        if query_album:
            s = dict(s, query_album=qa)
            album = dict(album, summary=s)
        self.candidates, self.refs = {}, []
        ref_titles = [t["guess_title"] for t in _reference_set(album)]

        # 1. RemyWiki + SilentBlue
        for key in ("remy", "silentblue"):
            name = mediawiki.WIKIS[key]["name"]
            self.stage(key, "busy", f"Searching {name}")
            try:
                cands = mediawiki.find_albums(key, qa, qr, log=lambda m: self.log(m, key))
            except Exception as e:
                self.log(f"{name}: error {e}", key, "err")
                cands = []
            self._add(cands, album)
            top = max((c["score"] for c in cands), default=0)
            self.stage(key, "hit" if top >= GOOD_ENOUGH else ("weak" if cands else "miss"),
                       f"{len(cands)} album page(s)" + (f", best {top:.0%}" if cands else ""))

        # 2. BEMANIWiki
        self.stage("bemaniwiki", "busy", "Searching BEMANIWiki")
        try:
            cands, refs = bemaniwiki.find(qa, qr, ref_titles, log=lambda m: self.log(m, "bemaniwiki"))
        except Exception as e:
            self.log(f"BEMANIWiki: error {e}", "bemaniwiki", "err")
            cands, refs = [], []
        self.refs += refs
        self._add(cands, album)
        self.stage("bemaniwiki", "hit" if cands else ("weak" if refs else "miss"),
                   f"{len(cands)} usable, {len(refs)} related page(s)")

        best = self.best()
        # 3. Discogs
        if deep or not best or best["score"] < GOOD_ENOUGH:
            self.stage("discogs", "busy", "Searching Discogs")
            hits = discogs.search(qa, qr, log=lambda m: self.log(m, "discogs"))
            loaded = []
            for h in hits[:3]:
                c = discogs.load(h, log=lambda m: self.log(m, "discogs"))
                if c:
                    loaded.append(c)
            self._add(loaded, album)
            top = max((c["score"] for c in loaded), default=0)
            self.stage("discogs", "hit" if top >= GOOD_ENOUGH else ("weak" if loaded else "miss"),
                       f"{len(loaded)} release(s)" + (f", best {top:.0%}" if loaded else ""))
        else:
            self.stage("discogs", "skip", "Not needed — wiki match is strong")

        best = self.best()
        # 4. Web search, then follow known links
        if deep or not best or best["score"] < GOOD_ENOUGH:
            self.stage("web", "busy", "Searching the web")
            q = f"{qr} {qa} CD".strip()
            results = websearch.search(q, log=lambda m: self.log(m, "web"))
            if not results and qr:
                results = websearch.search(f"{qa} BEMANI CD", log=lambda m: self.log(m, "web"))
            followed = []
            remy_titles: dict[str, list[str]] = defaultdict(list)
            for r in results[:15]:
                if r["known"]:
                    self.refs.append({"source": r["site"], "title": r["title"], "url": r["url"]})
                rt = websearch.remywiki_title(r["url"])
                if rt:
                    remy_titles[rt[0]].append(rt[1])
                elif r["site"] == "Discogs" and len(followed) < 2:
                    c = discogs.load_url(r["url"], log=lambda m: self.log(m, "web"))
                    if c:
                        followed.append(c)
                elif r["site"] == "VGMdb" and len(followed) < 3:
                    c = websearch.vgmdb_album(r["url"], log=lambda m: self.log(m, "web"))
                    if c:
                        followed.append(c)
            for wiki, titles in remy_titles.items():
                followed += mediawiki.find_albums(wiki, "", "", extra_titles=titles,
                                                  log=lambda m: self.log(m, "web"))
            self._add(followed, album)
            self.refs.append({"source": "Google", "title": f"Google: {q}", "url": websearch.google_url(q)})
            top = max((c["score"] for c in followed), default=0)
            self.stage("web", "hit" if top >= GOOD_ENOUGH else ("weak" if results else "miss"),
                       f"{len(results)} result(s), {len(followed)} album page(s) followed")
        else:
            self.stage("web", "skip", "Not needed")

        best = self.best()
        if best:
            self.log(f"Best match: {best['source']} — {best['title']} ({best['score']:.0%})", "", "ok")
        else:
            self.log("No album page found. Try editing the search words, or open the links in your browser.", "", "warn")
        seen = set()
        refs = []
        for r in self.refs:
            if r["url"] not in seen:
                seen.add(r["url"]); refs.append(r)
        return {
            "candidates": [self.public(c) for c in sorted(self.candidates.values(), key=lambda c: -c["score"])],
            "best_id": best["id"] if best else None,
            "refs": refs,
            "query": {"album": qa, "artist": qr},
        }

    def run_service(self, album: dict, service: str, query_album: str = "", query_artist: str = "") -> dict:
        """Search one streaming service and merge its albums into the current candidate list."""
        from .sources import apple, spotify
        s = album["summary"]
        qa = (query_album or s["query_album"] or album["name"]).strip()
        qr = (query_artist or s["query_artist"] or "").strip()
        if query_album:
            album = dict(album, summary=dict(s, query_album=qa))
        mod, name = (apple, "Apple Music") if service == "apple" else (spotify, "Spotify")
        self.stage(service, "busy", f"Searching {name}")
        try:
            cands = mod.search(qa, qr, log=lambda m: self.log(m, service))
        except PermissionError as e:
            self.stage(service, "err", str(e))
            raise
        self._add(cands, album)
        top = max((c["score"] for c in cands), default=0)
        self.stage(service, "hit" if top >= GOOD_ENOUGH else ("weak" if cands else "miss"),
                   f"{len(cands)} album(s)" + (f", best {top:.0%}" if cands else ""))
        for c in cands:
            self.refs.append({"source": name, "title": c["title"], "url": c["url"]})
        best_here = max(cands, key=lambda c: c["score"], default=None)
        refs, seen = [], set()
        for r in self.refs:
            if r["url"] and r["url"] not in seen:
                seen.add(r["url"]); refs.append(r)
        return {
            "candidates": [self.public(c) for c in sorted(self.candidates.values(), key=lambda c: -c["score"])],
            "best_id": best_here["id"] if best_here else None,
            "refs": refs, "query": {"album": qa, "artist": qr},
        }

    @staticmethod
    def public(c: dict) -> dict:
        return {k: v for k, v in c.items() if not k.startswith("_")}

    # -------------------------------------------------------------- proposals
    def prepare(self, cid: str) -> dict:
        c = self.candidates[cid]
        if c["source_key"] in mediawiki.WIKIS and not c.get("_enriched"):
            mediawiki.enrich(c, log=lambda m: self.log(m, c["source_key"]))
        return c


def match_tracks(album: dict, cand: dict) -> dict[str, tuple[dict, float]]:
    """Map local path -> (candidate track, confidence), per format set."""
    ctracks = cand["tracks"]
    has_pos = any(t.get("disc") for t in ctracks) and any(t.get("track") for t in ctracks)
    by_set = defaultdict(list)
    for t in album["tracks"]:
        by_set[t["set"]].append(t)
    result: dict[str, tuple[dict, float]] = {}
    multi_disc = len({t.get("disc") for t in ctracks if t.get("disc")}) > 1
    for _set, locs in by_set.items():
        pairs = []
        for li, lt in enumerate(locs):
            ltitle = lt["guess_title"]
            for ci, ct in enumerate(ctracks):
                s = ratio(ltitle, ct["title"])
                pos = False
                if has_pos and lt.get("track") and ct.get("track") == lt["track"]:
                    ldisc = lt.get("disc") or 1
                    if not multi_disc or ct.get("disc") == ldisc:
                        pos = True
                if pos:
                    s = min(1.0, s + 0.35) if s >= 0.2 else max(s, 0.42)
                pairs.append((s, li, ci))
        pairs.sort(key=lambda x: -x[0])
        used_l, used_c = set(), set()
        for s, li, ci in pairs:
            if s < 0.45 or li in used_l or ci in used_c:
                continue
            used_l.add(li); used_c.add(ci)
            result[locs[li]["path"]] = (ctracks[ci], round(s, 3))
    return result


def local_proposal(album: dict) -> dict:
    """Proposal built only from file / folder names (no web)."""
    rows = []
    for lt in album["tracks"]:
        ch = {f: {"old": lt["fields"].get(f, "") or "", "new": v, "src": "file"}
              for f, v in (lt.get("suggest") or {}).items()}
        rows.append({"path": lt["path"], "changes": ch, "matched": bool(ch), "confidence": 0,
                     "wiki_title": "", "origin": ""})
    return {"rows": rows, "matched": sum(1 for r in rows if r["changes"]), "total": len(rows),
            "default_fields": ["title", "tracknumber", "discnumber", "album"], "unmatched_wiki": [],
            "local_only": True}


def build_proposal(album: dict, cand: dict) -> dict:
    matches = match_tracks(album, cand)
    partial = cand.get("partial") or cand.get("title_only")
    album_level = {} if cand.get("partial") else {
        "album": cand.get("title", ""), "albumartist": cand.get("artist", ""),
        "date": cand.get("date", ""), "catalog": cand.get("catalog", ""),
        "label": cand.get("label", ""),
    }
    if cand.get("genre"):
        album_level["genre"] = cand["genre"]
    discs = sorted({t["disc"] for t in cand["tracks"] if t.get("disc")})
    rows = []
    for lt in album["tracks"]:
        m = matches.get(lt["path"])
        new: dict[str, str] = dict(album_level)
        info = {"matched": bool(m), "confidence": m[1] if m else 0, "wiki_title": "", "origin": ""}
        if m:
            ct = m[0]
            info["wiki_title"] = ct["title"]
            info["origin"] = ct.get("origin", "")
            new["title"] = ct["title"]
            if ct.get("artist"):
                new["artist"] = ct["artist"]
            if not partial and ct.get("track"):
                new["tracknumber"] = str(ct["track"])
            if not partial and ct.get("disc") and len(discs) > 1:
                new["discnumber"] = str(ct["disc"])
            if ct.get("composer"):
                new["composer"] = ct["composer"]
            if ct.get("genre") and "genre" not in new:
                new["genre"] = ct["genre"].title() if ct["genre"].isupper() else ct["genre"]
            if ct.get("origin"):
                new["comment"] = ct["origin"]
        changes = {}
        for f, v in new.items():
            v = (v or "").strip()
            if not v:
                continue
            old = lt["fields"].get(f, "") or ""
            same = old.strip() == v or (f in ("tracknumber", "discnumber") and old.split("/")[0].strip().lstrip("0") == v.lstrip("0"))
            # keep a richer local credit ("dj TAKA feat. AiMEE" vs wiki "dj TAKA")
            if f in ("artist", "albumartist", "composer") and old and norm(v) and norm(v) in norm(old) and len(norm(old)) > len(norm(v)):
                same = True
            if not same:
                changes[f] = {"old": old, "new": v}
        # file-name fallback for gaps the wiki didn't fill (e.g. unmatched tracks)
        for f, v in (lt.get("suggest") or {}).items():
            if f not in changes and f not in new:
                changes[f] = {"old": lt["fields"].get(f, "") or "", "new": v, "src": "file"}
        rows.append({"path": lt["path"], "changes": changes, **info})
    matched = sum(1 for r in rows if r["matched"])
    return {"rows": rows, "matched": matched, "total": len(rows), "default_fields": DEFAULT_FIELDS,
            "unmatched_wiki": [t["title"] for t in cand["tracks"]
                               if all(m[0] is not t for m in matches.values())][:60]}


def normalized_equal(a: str, b: str) -> bool:
    return norm(a) == norm(b)
