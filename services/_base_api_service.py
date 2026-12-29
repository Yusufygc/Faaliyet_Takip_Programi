# services/_base_api_service.py
from __future__ import annotations

import time
import threading
import datetime
from typing import TYPE_CHECKING
from logger_setup import logger
from exceptions import RateLimitError, ApiError
from version import __version__

if TYPE_CHECKING:
    import requests

ITEMS_PER_PAGE = 20
_SEED_CACHE_TTL_SEC = 14 * 24 * 3600

# Open Library gibi servisler istemciyi tanımlayan bir User-Agent ister.
_HEADERS = {"User-Agent": f"FaaliyetTakip/{__version__} (kisisel masaustu uygulamasi)"}

_MAX_RETRIES = 3
_BASE_DELAY = 1.0  # saniye

# İstekler arası minimum bekleme (host başına) — 429 baskısını düşürür.
_MIN_REQUEST_INTERVAL = 0.4  # saniye
_last_request_times: dict[str, float] = {}
_throttle_lock = threading.Lock()
_session_lock = threading.Lock()
_shared_session: requests.Session | None = None


def _get_session() -> requests.Session:
    """Paylaşılan HTTP Session (TCP/TLS connection pooling)."""
    global _shared_session
    if _shared_session is None:
        with _session_lock:
            if _shared_session is None:
                import requests

                session = requests.Session()
                session.headers.update(_HEADERS)
                _shared_session = session
    return _shared_session


def _throttle(url: str) -> None:
    """Aynı host'a art arda istek arasında en az _MIN_REQUEST_INTERVAL bekletir.

    Kilit içinde yalnızca izin zaman damgası rezerve edilir; uyuma kilit dışında yapılır
    ki farklı host'lar ve paralel iş parçacıkları birbirini bloke etmesin."""
    from urllib.parse import urlparse
    host = urlparse(url).netloc
    with _throttle_lock:
        now = time.monotonic()
        next_allowed = max(now, _last_request_times.get(host, 0.0) + _MIN_REQUEST_INTERVAL)
        wait = next_allowed - now
        _last_request_times[host] = next_allowed
    if wait > 0:
        time.sleep(wait)


_TMDB_BASE = "https://api.themoviedb.org/3"


class _BaseApiService:
    def _get_key(self, name: str) -> str:
        try:
            import keyring
            from constants import KEYRING_APP_NAME
            return keyring.get_password(KEYRING_APP_NAME, name) or ""
        except Exception:
            return ""

    def get_date_range(self, period):
        now = datetime.datetime.now()

        if period == 'this_month':
            return now.replace(day=1).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")
        elif period == 'last_year':
            last_year = now.year - 1
            return (
                datetime.datetime(last_year, 1, 1).strftime("%Y-%m-%d"),
                datetime.datetime(last_year, 12, 31).strftime("%Y-%m-%d"),
            )
        elif period == 'new_releases':
            return (
                (now - datetime.timedelta(days=90)).strftime("%Y-%m-%d"),
                now.strftime("%Y-%m-%d"),
            )
        elif period == 'upcoming':
            return (
                now.strftime("%Y-%m-%d"),
                (now + datetime.timedelta(days=90)).strftime("%Y-%m-%d"),
            )
        return None, None

    def _request_with_retry(self, url: str, params: dict, timeout: int = 10) -> requests.Response:
        """Exponential backoff retry ile GET isteği atar.

        Retry: 429, 5xx, network/timeout hatası.
        No retry: 4xx (401, 403, 404 vb.).
        Raises ApiError veya RateLimitError on failure.
        """
        import requests  # ağır import; ilk istekte yüklenir

        session = _get_session()
        last_exc = None
        for attempt in range(_MAX_RETRIES):
            _throttle(url)
            try:
                resp = session.get(url, params=params, headers=_HEADERS, timeout=timeout)
            except requests.Timeout:
                delay = _BASE_DELAY * (2 ** attempt)
                logger.warning(f"Timeout ({attempt + 1}/{_MAX_RETRIES}): {url}")
                if attempt < _MAX_RETRIES - 1:
                    time.sleep(delay)
                last_exc = ApiError(f"Timeout: {url}")
                continue
            except requests.ConnectionError as e:
                delay = _BASE_DELAY * (2 ** attempt)
                logger.warning(f"Bağlantı hatası ({attempt + 1}/{_MAX_RETRIES}): {url}: {e}")
                if attempt < _MAX_RETRIES - 1:
                    time.sleep(delay)
                last_exc = ApiError(f"Bağlantı hatası: {url}")
                continue
            except requests.RequestException as e:
                logger.error(f"Ağ hatası: {url}: {e}")
                raise ApiError(f"Ağ hatası: {url}: {e}") from e

            if resp.status_code == 429:
                retry_after = float(resp.headers.get('Retry-After', _BASE_DELAY * (2 ** attempt)))
                logger.warning(f"Rate limit (429): {url} — {retry_after:.0f}s bekleniyor")
                time.sleep(retry_after)
                last_exc = RateLimitError(url)
                continue

            if resp.status_code >= 500:
                delay = _BASE_DELAY * (2 ** attempt)
                logger.warning(f"Sunucu hatası ({resp.status_code}, {attempt + 1}/{_MAX_RETRIES}): {url} — {delay}s bekleniyor")
                time.sleep(delay)
                last_exc = ApiError(f"HTTP {resp.status_code}: {url}", status_code=resp.status_code)
                continue

            if resp.status_code >= 400:
                logger.error(f"İstemci hatası ({resp.status_code}): {url}")
                raise ApiError(f"HTTP {resp.status_code}: {url}", status_code=resp.status_code)

            return resp  # başarı

        raise last_exc or ApiError(f"Tüm denemeler başarısız: {url}")

    def _fetch_paginated(self, url: str, params: dict, parser_fn, genre_id=None, timeout: int = 10,
                         require_image: bool = True, limit: int = ITEMS_PER_PAGE) -> list:
        """Retry destekli GET + sonuç parse. ApiError/RateLimitError raise edebilir.

        `require_image=False`: görseli olmayan sonuçlar da döner (arama için); `limit`: en çok kaç sonuç."""
        resp = self._request_with_retry(url, params, timeout)

        results = []
        for item in resp.json().get("results", []):
            if genre_id and genre_id not in item.get("genre_ids", []):
                continue
            parsed = parser_fn(item)
            if parsed.get("image") or not require_image:
                results.append(parsed)
            if len(results) >= limit:
                break
        return results

    @staticmethod
    def _normalize_seeds(titles: list) -> list[tuple[str, float]]:
        """Tohum listesini (başlık, ağırlık) çiftlerine çevirir; str ve (str, weight) kabul eder."""
        normalized: list[tuple[str, float]] = []
        for entry in titles or []:
            if isinstance(entry, (list, tuple)) and len(entry) >= 2:
                title = str(entry[0] or "").strip()
                weight = float(entry[1] or 1.0)
            else:
                title = str(entry or "").strip()
                weight = 1.0
            if title:
                normalized.append((title, weight))
        return normalized

    @staticmethod
    def _format_reason(seed_names: list[str]) -> str:
        unique = list(dict.fromkeys(s for s in seed_names if s))
        if not unique:
            return ""
        if len(unique) == 1:
            return f"{unique[0]} benzeri"
        return f"{unique[0]} ve {unique[1]} benzeri"

    def _resolve_tmdb_seed(self, kind: str, title: str, api_key: str, seed_cache=None):
        """Tohum başlığını TMDB kimliğine çözer; varsa disk önbelleği kullanır."""
        from utils import norm_key

        cache_key = f"seed:tmdb_{kind}:{norm_key(kind, title)}"
        if seed_cache is not None:
            cached = seed_cache.get(cache_key)
            if isinstance(cached, dict) and cached.get("id"):
                return cached["id"], str(cached.get("title") or title)

        found = self._request_with_retry(
            f"{_TMDB_BASE}/search/{kind}",
            {'api_key': api_key, 'language': 'tr-TR', 'query': title, 'page': 1},
        ).json().get('results', [])
        if not found:
            return None, title
        seed_id = found[0].get('id')
        matched_title = str(found[0].get('title') or found[0].get('name') or title)
        if seed_id and seed_cache is not None:
            seed_cache.set(cache_key, {"id": seed_id, "title": matched_title}, _SEED_CACHE_TTL_SEC)
        return seed_id, matched_title

    def _tmdb_personal(self, kind: str, titles: list, parse_item, per_seed_limit: int = 20, seed_cache=None) -> list:
        """Kullanıcının sevdiği başlıklardan (tohum) ağırlıklı TMDB önerileri: `/<kind>/<id>/recommendations`.

        Aynı içerik birden çok tohumda çıkarsa ağırlıkları toplanır; tohumların kendisi listeye girmez."""
        from constants import KEYRING_KEY_TMDB
        api_key = self._get_key(KEYRING_KEY_TMDB)
        scored: dict = {}
        seed_ids = set()
        for title, weight in self._normalize_seeds(titles)[:5]:
            try:
                seed_id, _matched = self._resolve_tmdb_seed(kind, title, api_key, seed_cache=seed_cache)
                if not seed_id:
                    continue
                seed_ids.add(seed_id)
                recs = self._request_with_retry(
                    f"{_TMDB_BASE}/{kind}/{seed_id}/recommendations",
                    {'api_key': api_key, 'language': 'tr-TR', 'page': 1},
                ).json().get('results', [])
            except (ApiError, RateLimitError):
                continue
            for item in recs[:per_seed_limit]:
                parsed = parse_item(item)
                if not parsed.get('image'):
                    continue
                entry = scored.setdefault(parsed['id'], [parsed, 0.0, []])
                entry[1] += weight
                if title not in entry[2]:
                    entry[2].append(title)
        ordered = sorted(scored.values(), key=lambda e: (-e[1], -(e[0].get('rating') or 0)))
        candidates = []
        for parsed, _score, matched_seeds in ordered:
            if parsed['id'] in seed_ids or parsed.get('adult'):
                continue
            parsed['reason'] = self._format_reason(matched_seeds)
            candidates.append(parsed)
        high_quality = [it for it in candidates if (it.get('rating') or 0) >= 6.8]
        return high_quality if len(high_quality) >= 6 else candidates

    def _tmdb_seed_recommendations(self, kind: str, seed_title: str, parse_item, limit: int = 14, seed_cache=None) -> list:
        """Tek bir tohum başlığına doğrudan benzer TMDB önerilerini döndürür (vitrin şeridi için)."""
        from constants import KEYRING_KEY_TMDB
        api_key = self._get_key(KEYRING_KEY_TMDB)
        try:
            seed_id, _matched = self._resolve_tmdb_seed(kind, seed_title, api_key, seed_cache=seed_cache)
            if not seed_id:
                return []
            recs = self._request_with_retry(
                f"{_TMDB_BASE}/{kind}/{seed_id}/recommendations",
                {'api_key': api_key, 'language': 'tr-TR', 'page': 1},
            ).json().get('results', [])
        except (ApiError, RateLimitError):
            return []
        results = []
        for item in recs:
            parsed = parse_item(item)
            if not parsed.get('image') or parsed.get('id') == seed_id:
                continue
            parsed['reason'] = f"{seed_title} benzeri"
            results.append(parsed)
            if len(results) >= limit:
                break
        return results
