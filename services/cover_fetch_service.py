# services/cover_fetch_service.py
from __future__ import annotations

from collections import OrderedDict
import threading

from PySide6.QtCore import QThreadPool, QRunnable
from constants import KEYRING_KEY_TMDB, KEYRING_KEY_RAWG
from logger_setup import logger

_TMDB_BASE = "https://api.themoviedb.org/3"
_RAWG_BASE = "https://api.rawg.io/api"
_OPENLIB_URL = "https://openlibrary.org/search.json"
_OPENLIB_COVER = "https://covers.openlibrary.org/b/id/{cover_id}-M.jpg"
_OPENLIB_HEADERS = {"User-Agent": "FaaliyetTakip (kisisel masaustu uygulamasi)"}
_TIMEOUT = 8  # saniye
_MAX_CACHE_SIZE = 500

_session_lock = threading.Lock()
_shared_session = None


def _get_session():
    """Paylaşılan HTTP Session (TCP/TLS connection pooling)."""
    global _shared_session
    if _shared_session is None:
        with _session_lock:
            if _shared_session is None:
                import requests

                _shared_session = requests.Session()
    return _shared_session


def _get_key(name: str) -> str:
    try:
        import keyring
        from constants import KEYRING_APP_NAME
        return keyring.get_password(KEYRING_APP_NAME, name) or ""
    except Exception:
        return ""


class CoverFetchWorker(QRunnable):
    def __init__(self, name: str, activity_type: str, callback):
        super().__init__()
        self.name = name
        self.activity_type = activity_type
        self.callback = callback

    def run(self):
        url = CoverFetchService._search_cover(self.name, self.activity_type)
        self.callback(url)


class CoverFetchService:
    """Aktivite adı + türüne göre kapak görseli URL'si arar.
    Sınırlı LRU önbellek ve in-flight deduplication ile gereksiz ağ istekleri engellenir.
    """

    _lock = threading.Lock()
    _cache: OrderedDict[tuple[str, str], str | None] = OrderedDict()
    _in_flight: dict[tuple[str, str], list] = {}

    @classmethod
    def get_cached_cover(cls, name: str, activity_type: str) -> str | None:
        key = (name.strip().lower(), activity_type.strip())
        with cls._lock:
            if key in cls._cache:
                cls._cache.move_to_end(key)
                return cls._cache[key]
        return None

    @classmethod
    def _store_cache(cls, key: tuple[str, str], url: str | None) -> None:
        with cls._lock:
            cls._cache[key] = url
            cls._cache.move_to_end(key)
            while len(cls._cache) > _MAX_CACHE_SIZE:
                cls._cache.popitem(last=False)

    @classmethod
    def get_cover_async(cls, name: str, activity_type: str, callback) -> None:
        """Kapak URL'sini asenkron getirir. callback(url_or_None) döner."""
        clean_name = (name or "").strip()
        clean_type = (activity_type or "").strip()
        key = (clean_name.lower(), clean_type)

        with cls._lock:
            if key in cls._cache:
                cls._cache.move_to_end(key)
                cached = cls._cache[key]
                has_cached = True
            else:
                has_cached = False
                if key in cls._in_flight:
                    cls._in_flight[key].append(callback)
                    return
                cls._in_flight[key] = [callback]

        if has_cached:
            callback(cached)
            return

        def _on_done(url):
            cls._store_cache(key, url)
            with cls._lock:
                waiters = cls._in_flight.pop(key, [])
            for cb in waiters:
                try:
                    cb(url)
                except Exception as exc:
                    logger.debug(f"CoverFetchService callback hatası: {exc}")

        worker = CoverFetchWorker(clean_name, clean_type, _on_done)
        QThreadPool.globalInstance().start(worker)

    @classmethod
    def _search_cover(cls, name: str, activity_type: str) -> str | None:
        try:
            t = activity_type.lower()
            if "film" in t:
                return cls._tmdb_movie(name)
            elif "dizi" in t:
                return cls._tmdb_tv(name)
            elif "oyun" in t:
                return cls._rawg(name)
            elif "kitap" in t:
                return cls._open_library(name)
        except Exception as e:
            logger.debug(f"CoverFetchService._search_cover hata [{activity_type}] {name!r}: {e}")
        return None

    # ── TMDB ──────────────────────────────────────────────────────────────────

    @staticmethod
    def _tmdb_movie(name: str) -> str | None:
        key = _get_key(KEYRING_KEY_TMDB)
        if not key:
            return None
        try:
            resp = _get_session().get(
                f"{_TMDB_BASE}/search/movie",
                params={"api_key": key, "query": name, "language": "tr-TR", "page": 1},
                timeout=_TIMEOUT,
            )
            if resp.status_code != 200:
                return None
            results = resp.json().get("results", [])
            for item in results:
                path = item.get("poster_path")
                if path:
                    return f"https://image.tmdb.org/t/p/w500{path}"
        except Exception:
            pass
        return None

    @staticmethod
    def _tmdb_tv(name: str) -> str | None:
        key = _get_key(KEYRING_KEY_TMDB)
        if not key:
            return None
        try:
            resp = _get_session().get(
                f"{_TMDB_BASE}/search/tv",
                params={"api_key": key, "query": name, "language": "tr-TR", "page": 1},
                timeout=_TIMEOUT,
            )
            if resp.status_code != 200:
                return None
            results = resp.json().get("results", [])
            for item in results:
                path = item.get("poster_path")
                if path:
                    return f"https://image.tmdb.org/t/p/w500{path}"
        except Exception:
            pass
        return None

    # ── RAWG ──────────────────────────────────────────────────────────────────

    @staticmethod
    def _rawg(name: str) -> str | None:
        key = _get_key(KEYRING_KEY_RAWG)
        params: dict = {"search": name, "page_size": 5}
        if key:
            params["key"] = key
        try:
            resp = _get_session().get(f"{_RAWG_BASE}/games", params=params, timeout=_TIMEOUT)
            if resp.status_code != 200:
                return None
            for item in resp.json().get("results", []):
                img = item.get("background_image")
                if img:
                    return img
        except Exception:
            pass
        return None

    # ── Open Library ──────────────────────────────────────────────────────────

    @staticmethod
    def _open_library(name: str) -> str | None:
        params = {"title": name, "limit": 5, "fields": "title,cover_i"}
        try:
            resp = _get_session().get(_OPENLIB_URL, params=params, headers=_OPENLIB_HEADERS, timeout=_TIMEOUT)
            if resp.status_code != 200:
                return None
            for doc in resp.json().get("docs", []):
                cover_id = doc.get("cover_i")
                if cover_id:
                    return _OPENLIB_COVER.format(cover_id=cover_id)
        except Exception:
            pass
        return None
