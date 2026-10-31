# services/game_api_service.py
import datetime
from logger_setup import logger
from services._base_api_service import _BaseApiService, ITEMS_PER_PAGE
from services.content_filter import rawg_item_adult
from services.discover_filters import DiscoverFilters
from services.recommendation_config import PERIODS
from constants import KEYRING_KEY_RAWG
from exceptions import RateLimitError, ApiError

_RAWG_BASE = "https://api.rawg.io/api"
_AND_FETCH_SIZE = 40   # VE modunda sunucu VEYA döndürür; istemcide süzmek için daha geniş sayfa istenir


class GameApiService(_BaseApiService):

    def fetch(self, period, flt: DiscoverFilters | None = None, page=1, is_turkish=False) -> list:
        flt = flt or DiscoverFilters()
        period_type = PERIODS.get(period, {}).get('type', 'date_range')
        try:
            if period_type in ('date_range', 'new'):
                start, end = self.get_date_range('new_releases' if period_type == 'new' else period)
                if not start:
                    return []
                return self._list(page, flt, '-added', f"{start},{end}")
            if period_type == 'upcoming':
                now = datetime.datetime.now()
                end = now + datetime.timedelta(days=180)
                return self._list(page, flt, 'released', f"{now:%Y-%m-%d},{end:%Y-%m-%d}")
            if period_type in ('top_rated', 'cult', 'hidden'):
                return self._list(page, flt, '-metacritic', flt.year_dates() and ",".join(flt.year_dates()), {'metacritic': '80,100'})
            return self._list(page, flt, '-added', flt.year_dates() and ",".join(flt.year_dates()))
        except RateLimitError as e:
            logger.warning(f"Oyun API rate limit aşıldı: {e.url}")
        except ApiError as e:
            logger.error(f"Oyun API hatası: {e}")
        except Exception as e:
            logger.error(f"Oyun API beklenmeyen hata: {e}")
        return []

    def _list(self, page, flt: DiscoverFilters, ordering, dates=None, extra=None) -> list:
        """RAWG `/games`: tür (sunucuda VEYA; VE için istemci süzmesi), platform, tarih aralığı."""
        and_filter = len(flt.genres) > 1 and not flt.any_mode
        params = {
            'key': self._get_key(KEYRING_KEY_RAWG),
            'ordering': ordering,
            'page_size': _AND_FETCH_SIZE if and_filter else ITEMS_PER_PAGE,
            'page': page,
        }
        if extra:
            params.update(extra)
        if dates:
            params['dates'] = dates
        if flt.genres:
            params['genres'] = ",".join(str(g) for g in flt.genres)
        if flt.platform:
            params['platforms'] = flt.platform
        results = self._fetch_paginated(f"{_RAWG_BASE}/games", params, self._parse_item, limit=_AND_FETCH_SIZE)
        if and_filter:
            wanted = set(flt.genres)
            results = [r for r in results if wanted <= set(r.get('genre_slugs') or [])]
        return results[:ITEMS_PER_PAGE]

    def search(self, query, page=1, show_adult=False) -> list:
        """Başlığa göre arama (RAWG); görseli olmayan sonuçlar da döner. +18 süzmesi köprüde `adult` bayrağıyla yapılır."""
        params = {
            'key': self._get_key(KEYRING_KEY_RAWG),
            'search': query,
            'page_size': ITEMS_PER_PAGE,
            'page': page,
        }
        try:
            return self._fetch_paginated(f"{_RAWG_BASE}/games", params, self._parse_item, require_image=False)
        except RateLimitError as e:
            logger.warning(f"Oyun arama rate limit aşıldı: {e.url}")
        except ApiError as e:
            logger.error(f"Oyun arama hatası: {e}")
        except Exception as e:
            logger.error(f"Oyun arama beklenmeyen hata: {e}")
        return []

    def fetch_personal(self, titles) -> list:
        """Sevilen oyunlarla aynı türdeki yüksek puanlı oyunlar (tek sayfa).

        RAWG'ın `/games/{id}/suggested` ucu ücretli planda (401 verir): tohum oyunun türleri alınıp
        o türlerde Metacritic'e göre sıralı liste istenir."""
        key = self._get_key(KEYRING_KEY_RAWG)
        scored: dict = {}
        seed_ids = set()
        for title in titles[:3]:
            try:
                found = self._request_with_retry(f"{_RAWG_BASE}/games", {'key': key, 'search': title, 'page_size': 1}).json().get('results', [])
                if not found:
                    continue
                seed_id = found[0].get('id')
                seed_ids.add(seed_id)
                genres = self._request_with_retry(f"{_RAWG_BASE}/games/{seed_id}", {'key': key}).json().get('genres', [])
                slugs = ",".join(g['slug'] for g in genres[:2] if g.get('slug'))
                if not slugs:
                    continue
                recs = self._request_with_retry(f"{_RAWG_BASE}/games", {
                    'key': key, 'genres': slugs, 'ordering': '-metacritic', 'metacritic': '75,100', 'page_size': 20,
                }).json().get('results', [])
            except (ApiError, RateLimitError):
                continue
            except Exception as e:
                logger.error(f"Oyun sana özel öneri hatası: {e}")
                continue
            for item in recs:
                parsed = self._parse_item(item)
                if not parsed.get('image'):
                    continue
                entry = scored.setdefault(parsed['id'], [parsed, 0])
                entry[1] += 1
        ordered = sorted(scored.values(), key=lambda e: (-e[1], -(e[0].get('rating') or 0)))
        return [e[0] for e in ordered if e[0]['id'] not in seed_ids]

    def _parse_item(self, item) -> dict:
        return {
            'title': item.get('name'),
            'description': f"Rating: {item.get('rating', 0)}/5 | {item.get('ratings_count', 0)} oy",
            'rating': item.get('rating', 0) * 2,
            'image': item.get('background_image'),
            'date': item.get('released', ''),
            'type': 'Oyun',
            'id': item.get('id'),
            'genre_slugs': [g.get('slug') for g in item.get('genres') or [] if g.get('slug')],
            'adult': rawg_item_adult(item),
        }

    def fetch_details(self, game_id) -> dict:
        try:
            resp = self._request_with_retry(
                f"{_RAWG_BASE}/games/{game_id}",
                {'key': self._get_key(KEYRING_KEY_RAWG)},
            )
            data = resp.json()
            genres = ", ".join(g.get('name', '') for g in data.get('genres', []) if g.get('name'))
            platforms = ", ".join(
                p.get('platform', {}).get('name', '')
                for p in data.get('platforms', [])
                if p.get('platform', {}).get('name')
            )
            desc_raw = data.get('description_raw') or ""
            description = (desc_raw[:500] + "...") if len(desc_raw) > 500 else desc_raw
            playtime = data.get('playtime')
            stores = ", ".join(
                st.get('store', {}).get('name', '') for st in data.get('stores') or [] if st.get('store', {}).get('name')
            )
            return {
                'genres': genres,
                'platforms': platforms,
                'description': description,
                'playtime': f"~{playtime} saat" if playtime else "",
                'metacritic': data.get('metacritic') or 0,
                'stores': stores,
                'linkUrl': data.get('website') or "",
                'linkLabel': 'Resmi Site',
            }
        except (ApiError, RateLimitError) as e:
            logger.warning(f"Oyun detay hatası: {e}")
            return {}
        except Exception as e:
            logger.error(f"Oyun detay beklenmeyen hata: {e}")
            return {}
