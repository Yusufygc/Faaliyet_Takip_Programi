# services/game_api_service.py
import datetime
from logger_setup import logger
from services._base_api_service import _BaseApiService, ITEMS_PER_PAGE, _SEED_CACHE_TTL_SEC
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
            if period_type == 'top_rated':
                return self._list(page, flt, '-metacritic', flt.year_dates() and ",".join(flt.year_dates()), {'metacritic': '82,100'})
            if period_type == 'cult':
                cult_dates = (flt.year_dates() and ",".join(flt.year_dates())) or '1990-01-01,2015-12-31'
                return self._list(page, flt, '-rating', cult_dates, {'metacritic': '78,100'})
            if period_type == 'hidden':
                return self._list(
                    page,
                    flt,
                    '-metacritic',
                    flt.year_dates() and ",".join(flt.year_dates()),
                    {'metacritic': '75,92'},
                    hidden_gems=True,
                )
            return self._list(page, flt, '-added', flt.year_dates() and ",".join(flt.year_dates()))
        except RateLimitError as e:
            logger.warning(f"Oyun API rate limit aşıldı: {e.url}")
        except ApiError as e:
            logger.error(f"Oyun API hatası: {e}")
        except Exception as e:
            logger.error(f"Oyun API beklenmeyen hata: {e}")
        return []

    def _list(self, page, flt: DiscoverFilters, ordering, dates=None, extra=None, hidden_gems=False) -> list:
        """RAWG `/games`: tür (sunucuda VEYA; VE için istemci süzmesi), platform, tarih aralığı, sıralama."""
        and_filter = len(flt.genres) > 1 and not flt.any_mode
        effective_ordering = ordering
        if flt.sort_mode == "rating":
            effective_ordering = "-metacritic"
        elif flt.sort_mode == "year":
            effective_ordering = "-released"
        elif flt.sort_mode == "title":
            effective_ordering = "name"

        wide_fetch = and_filter or hidden_gems
        params = {
            'key': self._get_key(KEYRING_KEY_RAWG),
            'ordering': effective_ordering,
            'page_size': _AND_FETCH_SIZE if wide_fetch else ITEMS_PER_PAGE,
            'page': page,
        }
        if extra:
            params.update(extra)
        if flt.min_rating >= 6 and 'metacritic' not in params:
            params['metacritic'] = f"{int(flt.min_rating * 10)},100"
        if dates:
            params['dates'] = dates
        if flt.genres:
            params['genres'] = ",".join(str(g) for g in flt.genres)
        if flt.platform:
            params['platforms'] = flt.platform
        results = self._fetch_paginated(
            f"{_RAWG_BASE}/games",
            params,
            self._parse_item,
            limit=_AND_FETCH_SIZE if wide_fetch else ITEMS_PER_PAGE,
        )
        if and_filter:
            wanted = set(flt.genres)
            results = [r for r in results if wanted <= set(r.get('genre_slugs') or [])]
        if hidden_gems:
            gems = [r for r in results if 40 <= int(r.get('ratings_count') or 0) <= 1500]
            if gems:
                results = gems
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

    _BROAD_GENRE_SLUGS = frozenset({"action", "adventure", "indie", "casual"})

    def _pick_specific_genres(self, genre_slugs: list[str]) -> list[str]:
        """RAWG VEYA (OR) döndürdüğü için genel türler yerine özgün türleri öne alır."""
        specific = [s for s in genre_slugs if s not in self._BROAD_GENRE_SLUGS]
        if specific:
            return specific[:1]
        return genre_slugs[:1]

    def _resolve_game_seed(self, title: str, key: str, seed_cache=None):
        """Tohum oyunu RAWG'da arayıp (id, genre_slugs, tag_slugs) döndürür; varsa disk önbelleği kullanır."""
        from utils import norm_key

        cache_key = f"seed:rawg_v2:{norm_key('Oyun', title)}"
        if seed_cache is not None:
            cached = seed_cache.get(cache_key)
            if isinstance(cached, dict) and cached.get("id"):
                return cached["id"], list(cached.get("genres") or []), list(cached.get("tags") or [])

        found = self._request_with_retry(
            f"{_RAWG_BASE}/games", {'key': key, 'search': title, 'page_size': 1}
        ).json().get('results', [])
        if not found:
            return None, [], []
        seed_id = found[0].get('id')
        detail = self._request_with_retry(f"{_RAWG_BASE}/games/{seed_id}", {'key': key}).json()
        all_genres = [g['slug'] for g in detail.get('genres', []) if g.get('slug')]
        genre_slugs = all_genres[:2]
        tag_slugs = [t['slug'] for t in detail.get('tags', [])[:6] if t.get('slug')]
        if seed_id and seed_cache is not None:
            seed_cache.set(
                cache_key,
                {"id": seed_id, "genres": genre_slugs, "tags": tag_slugs},
                _SEED_CACHE_TTL_SEC,
            )
        return seed_id, genre_slugs, tag_slugs

    def fetch_personal(self, titles, seed_cache=None) -> list:
        """Sevilen oyunlarla aynı özgün tür/etiketteki yüksek puanlı oyunlar (tek sayfa).

        RAWG'ın `/games/{id}/suggested` ucu ücretli planda (401 verir): tohum oyunun özgün türü alınıp
        o türde Metacritic'e göre liste çekilir ve etiket örtüşmesiyle yeniden puanlanır."""
        key = self._get_key(KEYRING_KEY_RAWG)
        scored: dict = {}
        seed_ids = set()
        for title, weight in self._normalize_seeds(titles)[:3]:
            try:
                seed_id, genre_slugs, tag_slugs = self._resolve_game_seed(title, key, seed_cache=seed_cache)
                if not seed_id or not genre_slugs:
                    continue
                seed_ids.add(seed_id)
                query_slugs = self._pick_specific_genres(genre_slugs)
                # Not: tek değerli `genre_slugs` yoksa virgülle gönderilir (mevcut kontrat).
                slugs = ",".join(genre_slugs if len(titles) == 1 and isinstance(titles[0], str) else query_slugs)
                recs = self._request_with_retry(f"{_RAWG_BASE}/games", {
                    'key': key, 'genres': slugs, 'ordering': '-metacritic', 'metacritic': '75,100', 'page_size': 30,
                }).json().get('results', [])
            except (ApiError, RateLimitError):
                continue
            except Exception as e:
                logger.error(f"Oyun sana özel öneri hatası: {e}")
                continue
            tag_set = set(tag_slugs)
            seed_genre_set = set(genre_slugs)
            for item in recs:
                parsed = self._parse_item(item)
                if not parsed.get('image'):
                    continue
                item_tags = {t.get('slug') for t in item.get('tags') or [] if t.get('slug')}
                item_genres = set(parsed.get('genre_slugs') or [])
                overlap = (len(tag_set & item_tags) * 0.4) + (len(seed_genre_set & item_genres) * 0.6)
                entry = scored.setdefault(parsed['id'], [parsed, 0.0, []])
                entry[1] += weight + overlap
                if title not in entry[2]:
                    entry[2].append(title)
        ordered = sorted(scored.values(), key=lambda e: (-e[1], -(e[0].get('rating') or 0)))
        results = []
        for parsed, _score, matched_seeds in ordered:
            if parsed['id'] in seed_ids or parsed.get('adult'):
                continue
            if matched_seeds:
                parsed['reason'] = f"{matched_seeds[0]} ile ortak türler"
            results.append(parsed)
        return results

    def fetch_seed_similar(self, seed_title, seed_cache=None) -> list:
        """Tek bir tohum oyununa benzer öneriler (vitrin şeridi için)."""
        key = self._get_key(KEYRING_KEY_RAWG)
        try:
            seed_id, genre_slugs, tag_slugs = self._resolve_game_seed(seed_title, key, seed_cache=seed_cache)
            if not seed_id or not genre_slugs:
                return []
            query_slugs = self._pick_specific_genres(genre_slugs)
            recs = self._request_with_retry(f"{_RAWG_BASE}/games", {
                'key': key, 'genres': ",".join(query_slugs), 'ordering': '-metacritic', 'metacritic': '75,100', 'page_size': 30,
            }).json().get('results', [])
        except Exception:
            return []
        tag_set = set(tag_slugs)
        seed_genre_set = set(genre_slugs)
        scored = []
        for item in recs:
            parsed = self._parse_item(item)
            if not parsed.get('image') or parsed.get('id') == seed_id or parsed.get('adult'):
                continue
            item_tags = {t.get('slug') for t in item.get('tags') or [] if t.get('slug')}
            item_genres = set(parsed.get('genre_slugs') or [])
            overlap = len(tag_set & item_tags) * 2 + len(seed_genre_set & item_genres) * 3
            parsed['reason'] = f"{seed_title} benzeri"
            scored.append((overlap, parsed.get('rating') or 0, parsed))
        scored.sort(key=lambda x: (-x[0], -x[1]))
        return [x[2] for x in scored[:14]]

    def _parse_item(self, item) -> dict:
        genre_names = [g.get('name') for g in item.get('genres') or [] if g.get('name')][:3]
        meta = item.get('metacritic')
        desc_parts = []
        if genre_names:
            desc_parts.append(", ".join(genre_names))
        if meta:
            desc_parts.append(f"Metacritic {meta}")
        return {
            'title': item.get('name'),
            'description': " · ".join(desc_parts) if desc_parts else "Oyun",
            'rating': (item.get('rating') or 0) * 2,
            'image': item.get('background_image'),
            'date': item.get('released', ''),
            'type': 'Oyun',
            'id': item.get('id'),
            'genre_slugs': [g.get('slug') for g in item.get('genres') or [] if g.get('slug')],
            'ratings_count': int(item.get('ratings_count') or 0),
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
