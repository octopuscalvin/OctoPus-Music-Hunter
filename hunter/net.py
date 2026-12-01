"""HTTP session with polite per-host rate limit and a small disk cache."""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

import requests

from . import APP_NAME, APP_VERSION

UA = f"OctoPusMusicHunter/{APP_VERSION} (personal music tagger)"
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")


def app_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or str(Path.home()))
    d = base / "OctoPusMusicHunter"
    if not d.exists():
        d.mkdir(parents=True, exist_ok=True)
        old = base / "OctoBemaniHunter" / "settings.json"   # carry settings over from the old name
        if old.exists():
            try:
                (d / "settings.json").write_bytes(old.read_bytes())
            except OSError:
                pass
    return d


CACHE_DIR = app_dir() / "cache"
CACHE_DIR.mkdir(exist_ok=True)
CACHE_TTL = 7 * 24 * 3600

_session = requests.Session()
_session.headers.update({"User-Agent": UA, "Accept-Language": "en,ja;q=0.8"})
_lock = threading.Lock()
_last: dict[str, float] = {}
_MIN_GAP = {"api.discogs.com": 1.1, "html.duckduckgo.com": 1.5}


def _throttle(host: str) -> None:
    gap = _MIN_GAP.get(host, 0.25)
    with _lock:
        wait = _last.get(host, 0) + gap - time.time()
        _last[host] = max(time.time(), _last.get(host, 0) + gap)
    if wait > 0:
        time.sleep(wait)


def _key(method: str, url: str, params, data) -> Path:
    raw = json.dumps([method, url, params, data], sort_keys=True, ensure_ascii=False, default=str)
    return CACHE_DIR / (hashlib.sha1(raw.encode("utf-8")).hexdigest() + ".bin")


def fetch(url: str, *, params=None, data=None, method: str = "GET", headers=None,
          cache: bool = True, timeout: float = 25, binary: bool = False, browser: bool = False):
    """Return text (or bytes if binary). Raises requests.HTTPError on failure."""
    k = _key(method, url, params, data)
    if cache and k.exists() and time.time() - k.stat().st_mtime < CACHE_TTL:
        b = k.read_bytes()
        return b if binary else b.decode("utf-8", "replace")
    _throttle(urlparse(url).netloc)
    h = dict(headers or {})
    if browser:
        h["User-Agent"] = BROWSER_UA
    for attempt in range(3):
        try:
            r = _session.request(method, url, params=params, data=data, headers=h, timeout=timeout)
            if r.status_code == 429 and attempt < 2:
                time.sleep(3 + attempt * 4)
                continue
            r.raise_for_status()
            break
        except requests.ConnectionError:
            if attempt == 2:
                raise
            time.sleep(1.5)
    content = r.content
    if cache:
        try:
            k.write_bytes(content if binary else r.text.encode("utf-8"))
        except OSError:
            pass
    return content if binary else r.text


def fetch_json(url: str, **kw):
    return json.loads(fetch(url, **kw))


def clear_cache() -> int:
    n = 0
    for p in CACHE_DIR.glob("*.bin"):
        try:
            p.unlink(); n += 1
        except OSError:
            pass
    return n
