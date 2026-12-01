"""Text normalisation and fuzzy similarity helpers shared by every source."""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

_PUNCT = re.compile(r"[\s\-‐‑‒–—―~〜～_.,:;!?¡¿'\"`´‘’“”«»()\[\]{}<>（）［］【】「」『』・･/\\|*+&＆#＃@$%^=]+")


def norm(s: str | None) -> str:
    """Aggressive normalisation for comparing music titles across sources."""
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", str(s)).lower()
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    s = s.replace("☆", " ").replace("★", " ").replace("♪", " ").replace("♥", " ")
    s = _PUNCT.sub(" ", s)
    return " ".join(s.split())


def tokens(s: str | None) -> set[str]:
    return set(norm(s).split())


def ratio(a: str | None, b: str | None) -> float:
    """Blend of sequence ratio and token-set overlap, 0..1."""
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    seq = SequenceMatcher(None, na, nb).ratio()
    ta, tb = set(na.split()), set(nb.split())
    inter = len(ta & tb)
    tset = inter / max(1, min(len(ta), len(tb)))
    jac = inter / max(1, len(ta | tb))
    # containment ("ABSOLUTE" vs "ABSOLUTE 2007") counts, but less than equality
    contain = 0.85 if (na in nb or nb in na) and min(len(na), len(nb)) >= 3 else 0.0
    return max(seq, 0.55 * tset + 0.45 * jac, contain)


_LEAD_NUM = re.compile(r"^\s*(?:(?:disc|cd|disk)\s*\d+\s*[-_. ]+)?(?:\d{1,2}\s*[-_.]\s*)?\d{1,3}(?:\s*[-_.)]\s*|\s+)")


def title_from_filename(stem: str) -> str:
    """'1-02 Tomorrow Perfume -vocal version-' -> 'Tomorrow Perfume -vocal version-'."""
    out = _LEAD_NUM.sub("", stem, count=1).strip()
    return out or stem


_DISC_RE = re.compile(r"(?:disc|disk|cd)\s*[-_ ]?\s*(\d{1,2})", re.I)


def disc_from_path(parts: list[str], stem: str) -> int | None:
    for p in reversed(parts):
        m = _DISC_RE.search(p)
        if m:
            return int(m.group(1))
    m = re.match(r"^\s*(\d)\s*-\s*\d{1,3}\b", stem)
    if m:
        return int(m.group(1))
    return None


def track_from_filename(stem: str) -> int | None:
    m = re.match(r"^\s*(?:\d\s*-\s*)?(\d{1,3})\b", stem)
    return int(m.group(1)) if m else None


def first_int(v) -> int | None:
    if v is None:
        return None
    m = re.search(r"\d+", str(v))
    return int(m.group(0)) if m else None


_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], 1)}


def parse_date(s: str | None) -> str:
    """'June 29th, 2007' / '2007.06.29' / '2007年6月29日' -> '2007-06-29' (or best partial)."""
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", s).strip()
    m = re.search(r"(\d{4})\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})", s)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.search(r"([A-Za-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", s)
    if m and m.group(1).lower()[:3] in {k[:3] for k in _MONTHS}:
        mon = next(v for k, v in _MONTHS.items() if k.startswith(m.group(1).lower()[:3]))
        return f"{m.group(3)}-{mon:02d}-{int(m.group(2)):02d}"
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+),?\s+(\d{4})", s)
    if m and m.group(2).lower()[:3] in {k[:3] for k in _MONTHS}:
        mon = next(v for k, v in _MONTHS.items() if k.startswith(m.group(2).lower()[:3]))
        return f"{m.group(3)}-{mon:02d}-{int(m.group(1)):02d}"
    m = re.search(r"([A-Za-z]+)\s+(\d{4})", s)
    if m and m.group(1).lower()[:3] in {k[:3] for k in _MONTHS}:
        mon = next(v for k, v in _MONTHS.items() if k.startswith(m.group(1).lower()[:3]))
        return f"{m.group(2)}-{mon:02d}"
    m = re.search(r"\b(19|20)\d{2}\b", s)
    return m.group(0) if m else ""


def split_folder_name(name: str) -> tuple[str, str]:
    """'dj TAKA~~milestone' -> ('dj TAKA', 'milestone'); 'Artist - Album' too."""
    for sep in ("~~", " -- ", " - ", " — ", "～～"):
        if sep in name:
            a, b = name.split(sep, 1)
            return a.strip(), b.strip()
    return "", name.strip()
