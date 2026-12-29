# services/_tmdb_service.py
"""TMDB film ve dizi servislerinin ortak gövdesi (dönem -> discover/uç eşlemesi, arama, detay, sana özel)."""
from logger_setup import logger
from services._base_api_service import _BaseApiService
from services.content_filter import TMDB_ADULT_KEYWORD_IDS, tmdb_item_adult
from services.discover_filters import DiscoverFilters
from services.recommendation_config import PERIODS
from constants import KEYRING_KEY_TMDB
from exceptions import RateLimitError, ApiError

_TMDB_BASE = "https://api.themoviedb.org/3"
ANIMATION_GENRE_ID = 16


class _TmdbService(_BaseApiService):
    """Alt sınıflar türe özgü alanları (KIND, başlık/tarih anahtarları, oy eşikleri) tanımlar."""

    KIND = "movie"                         # TMDB yol parçası: movie | tv
    LABEL = "Film"                         # log ve kategori adı
    TITLE_KEY = "title"
    DATE_KEY = "release_date"              # öğedeki tarih alanı
    DATE_FILTER = "primary_release_date"   # discover tarih parametresi öneki
    CULT_IDS: list = []
    UPCOMING_ENDPOINT = "upcoming"         # tür/yıl seçili değilken kullanılan uç
    TOP_RATED_VOTES = 300                  # tür/yıl seçiliyken "en iyi" için en az oy
    TOP_RATED_VOTES_TR = 100
    HIDDEN_VOTES = (50, 500)
    HIDDEN_VOTES_TR = (20, 200)

    # ------------------------------------------------------------ ortak yardımcılar

    def _params(self, page, show_adult) -> dict:
        params = {
            'api_key': self._get_key(KEYRING_KEY_TMDB),
            'language': 'tr-TR',
            'page': page,
            'include_adult': 'true' if show_adult else 'false',
        }
        if not show_adult:
            params['without_keywords'] = ",".join(str(k) for k in TMDB_ADULT_KEYWORD_IDS)
        return params

    def _discover(self, page, flt: DiscoverFilters, sort_by, extra=None, date_range=None, turkish=False) -> list:
        """`/discover/<tür>`: tür (VE: `,` / VEYA: `|`), anime, yıl/tarih, min puan, sıralama, +18 dışlaması ile."""
        params = self._params(page, flt.show_adult)
        effective_sort = sort_by
        if flt.sort_mode == "rating":
            effective_sort = "vote_average.desc"
        elif flt.sort_mode == "year":
            effective_sort = f"{self.DATE_FILTER}.desc"
        elif flt.sort_mode == "title":
            effective_sort = "title.asc" if self.KIND == "movie" else "name.asc"
        params['sort_by'] = effective_sort
        if extra:
            params.update(extra)
        if flt.min_rating > 0:
            params['vote_average.gte'] = max(float(params.get('vote_average.gte', 0) or 0), flt.min_rating)
            if 'vote_count.gte' not in params:
                params['vote_count.gte'] = 50
        if flt.sort_mode == "rating":
            params['vote_count.gte'] = max(int(params.get('vote_count.gte', 0) or 0), 100)

        genre_ids = list(flt.genres)
        client_genre = None
        if flt.anime:
            params['with_original_language'] = 'ja'
            if not genre_ids:
                genre_ids = [ANIMATION_GENRE_ID]
            elif flt.any_mode:
                client_genre = ANIMATION_GENRE_ID  # VEYA'da animasyon ek koşuldur: sunucuda ifade edilemez, istemcide süzülür
            elif ANIMATION_GENRE_ID not in genre_ids:
                genre_ids.append(ANIMATION_GENRE_ID)
        if genre_ids:
            params['with_genres'] = ("|" if flt.any_mode else ",").join(str(g) for g in genre_ids)
        if turkish:
            params['with_origin_country'] = 'TR'
        if date_range:
            params[f'{self.DATE_FILTER}.gte'], params[f'{self.DATE_FILTER}.lte'] = date_range
        return self._fetch_paginated(f"{_TMDB_BASE}/discover/{self.KIND}", params, self._parse_item, genre_id=client_genre)

    def _endpoint(self, name, page, extra=None) -> list:
        """Hazır uç (`/<tür>/popular` vb.): tür/yıl süzmesi yok."""
        params = {'api_key': self._get_key(KEYRING_KEY_TMDB), 'language': 'tr-TR', 'page': page}
        if extra:
            params.update(extra)
        return self._fetch_paginated(f"{_TMDB_BASE}/{self.KIND}/{name}", params, self._parse_item)

    # ------------------------------------------------------------ öneri listesi

    def fetch(self, period, flt: DiscoverFilters | None = None, page=1, is_turkish=False) -> list:
        flt = flt or DiscoverFilters()
        period_type = PERIODS.get(period, {}).get('type', 'date_range')
        try:
            if period_type in ('date_range', 'new'):
                start, end = self.get_date_range('new_releases' if period_type == 'new' else period)
                if not start:
                    return []
                return self._discover(page, flt, 'popularity.desc', date_range=(start, end), turkish=is_turkish)
            if period_type == 'cult':
                return self._cult(page, flt, is_turkish)
            if period_type == 'hidden':
                low, high = self.HIDDEN_VOTES_TR if is_turkish else self.HIDDEN_VOTES
                extra = {
                    'vote_count.gte': low,
                    'vote_count.lte': high,
                    'vote_average.gte': 7.5,
                    'without_genres': '99,10402',  # konser ve belgeselleri dışla
                }
                return self._discover(page, flt, 'vote_average.desc', extra, flt.year_dates(), is_turkish)
            if period_type == 'upcoming':
                return self._upcoming(page, flt, is_turkish)
            if period_type == 'top_rated':
                return self._top_rated(page, flt, is_turkish)
            return self._popular(page, flt, is_turkish)
        except RateLimitError as e:
            logger.warning(f"{self.LABEL} API rate limit aşıldı: {e.url}")
        except ApiError as e:
            logger.error(f"{self.LABEL} API hatası: {e}")
        except Exception as e:
            logger.error(f"{self.LABEL} API beklenmeyen hata: {e}")
        return []

    def _top_rated(self, page, flt, is_turkish) -> list:
        if is_turkish or flt.narrowed:
            votes = self.TOP_RATED_VOTES_TR if is_turkish else self.TOP_RATED_VOTES
            return self._discover(page, flt, 'vote_average.desc', {'vote_count.gte': votes}, flt.year_dates(), is_turkish)
        return self._endpoint('top_rated', page)

    def _popular(self, page, flt, is_turkish) -> list:
        if is_turkish or flt.narrowed:
            return self._discover(page, flt, 'popularity.desc', None, flt.year_dates(), is_turkish)
        return self._endpoint('popular', page)

    def _upcoming(self, page, flt, is_turkish) -> list:
        if is_turkish or flt.genres or flt.anime:
            return self._discover(page, flt, 'popularity.desc', None, self.get_date_range('upcoming'), is_turkish)
        extra = {'region': 'TR'} if self.KIND == 'movie' else None
        return self._endpoint(self.UPCOMING_ENDPOINT, page, extra)

    def _cult(self, page, flt, is_turkish=False) -> list:
        """Dinamik kült klasikler listesi: 2008 öncesi yüksek puanlı ve bol oylu yapımlar (tek istek)."""
        extra = {
            'vote_average.gte': 7.8,
            'vote_count.gte': 150 if is_turkish else 1500,
        }
        date_range = flt.year_dates() or ('1950-01-01', '2008-12-31')
        return self._discover(page, flt, 'vote_average.desc', extra, date_range, is_turkish)

    @staticmethod
    def _cult_matches(data: dict, parsed: dict, flt: DiscoverFilters) -> bool:
        ids = {g.get('id') for g in data.get('genres') or []}
        wanted = set(flt.genres)
        if flt.anime:
            if data.get('original_language') != 'ja':
                return False
            if ANIMATION_GENRE_ID not in ids and not flt.any_mode:
                return False
        if wanted and not (wanted & ids if flt.any_mode else wanted <= ids):
            return False
        if flt.year_range:
            year = str(parsed.get('date') or '')[:4]
            if not year.isdigit() or not (flt.year_range[0] <= int(year) <= flt.year_range[1]):
                return False
        return True

    # ------------------------------------------------------------ arama, sana özel, ayrıntı

    def search(self, query, page=1, show_adult=False) -> list:
        """Başlığa göre arama; görseli olmayan sonuçlar da döner."""
        params = {
            'api_key': self._get_key(KEYRING_KEY_TMDB),
            'language': 'tr-TR',
            'query': query,
            'page': page,
            'include_adult': 'true' if show_adult else 'false',
        }
        try:
            return self._fetch_paginated(f"{_TMDB_BASE}/search/{self.KIND}", params, self._parse_item, require_image=False, limit=20)
        except RateLimitError as e:
            logger.warning(f"{self.LABEL} arama rate limit aşıldı: {e.url}")
        except ApiError as e:
            logger.error(f"{self.LABEL} arama hatası: {e}")
        except Exception as e:
            logger.error(f"{self.LABEL} arama beklenmeyen hata: {e}")
        return []

    def fetch_personal(self, titles, seed_cache=None) -> list:
        """Sevilen başlıklardan ağırlıklı öneriler (tek sayfa)."""
        try:
            return self._tmdb_personal(self.KIND, titles, self._parse_item, seed_cache=seed_cache)
        except Exception as e:
            logger.error(f"{self.LABEL} sana özel öneri hatası: {e}")
            return []

    def fetch_seed_similar(self, seed_title, seed_cache=None) -> list:
        """Tek bir tohum başlığına benzer öneriler (vitrin şeridi için)."""
        try:
            return self._tmdb_seed_recommendations(self.KIND, seed_title, self._parse_item, seed_cache=seed_cache)
        except Exception as e:
            logger.error(f"{self.LABEL} tohum benzer öneri hatası: {e}")
            return []

    def _parse_item(self, item) -> dict:
        overview = item.get('overview', '')
        description = (overview[:500] + "...") if len(overview) > 500 else overview
        title = item.get(self.TITLE_KEY)
        return {
            'title': title,
            'description': description,
            'rating': item.get('vote_average', 0),
            'image': f"https://image.tmdb.org/t/p/w500{item['poster_path']}" if item.get('poster_path') else None,
            'date': item.get(self.DATE_KEY, ''),
            'type': self.LABEL,
            'id': item.get('id'),
            'adult': tmdb_item_adult(item, title or ""),
        }

    @staticmethod
    def _providers_text(data: dict) -> str:
        """Türkiye (TR) yayın/kiralama/satın alma sağlayıcıları."""
        region = (data.get('watch/providers') or {}).get('results', {}).get('TR') or {}
        parts = []
        for key, label in (('flatrate', 'Abonelik'), ('rent', 'Kiralama'), ('buy', 'Satın alma')):
            names = [p.get('provider_name') for p in region.get(key, []) if p.get('provider_name')]
            if names:
                parts.append(f"{label}: {', '.join(names[:6])}")
        return " · ".join(parts)

    @staticmethod
    def _trailer_url(data: dict) -> str:
        """İlk uygun YouTube fragmanı (önce Türkçe, sonra İngilizce)."""
        videos = [v for v in (data.get('videos') or {}).get('results', []) if v.get('site') == 'YouTube' and v.get('key')]
        trailers = [v for v in videos if v.get('type') == 'Trailer'] or videos
        trailers.sort(key=lambda v: 0 if v.get('iso_639_1') == 'tr' else 1)
        return f"https://www.youtube.com/watch?v={trailers[0]['key']}" if trailers else ""

    def _details_extra(self, data: dict) -> dict:
        """Alt sınıfa özgü ek ayrıntı alanları (süre, sezon vb.)."""
        return {}

    @staticmethod
    def _english_overview_fallback(data: dict) -> str:
        """Türkçe açıklama boşsa İngilizce çeviriden özeti alır."""
        tr_overview = str(data.get('overview') or '').strip()
        if tr_overview:
            return tr_overview
        translations = (data.get('translations') or {}).get('translations') or []
        for entry in translations:
            if entry.get('iso_639_1') == 'en':
                en_overview = str((entry.get('data') or {}).get('overview') or '').strip()
                if en_overview:
                    return en_overview
        return ""

    def _parse_similar(self, data: dict) -> list:
        """Önizleme modalı için en fazla 6 benzer yapım."""
        results = []
        for item in ((data.get('recommendations') or {}).get('results') or []):
            parsed = self._parse_item(item)
            if not parsed.get('image') or parsed.get('adult'):
                continue
            p_url = parsed['image']
            results.append({
                'id': parsed.get('id'),
                'title': str(parsed.get('title') or 'İsimsiz'),
                'category': self.LABEL,
                'poster': p_url,
                'image': p_url,
                'rating': float(parsed.get('rating') or 0.0),
                'year': str(parsed.get('date') or '')[:4],
                'overview': str(parsed.get('description') or ''),
                'adult': bool(parsed.get('adult')),
            })
            if len(results) >= 6:
                break
        return results

    def fetch_details(self, item_id) -> dict:
        try:
            data = self._request_with_retry(
                f"{_TMDB_BASE}/{self.KIND}/{item_id}",
                {
                    'api_key': self._get_key(KEYRING_KEY_TMDB),
                    'language': 'tr-TR',
                    'append_to_response': 'credits,videos,watch/providers,recommendations,translations',
                    'include_video_language': 'tr,en',
                },
            ).json()
            description = self._english_overview_fallback(data)
            if len(description) > 650:
                description = description[:650] + "..."
            details = {
                'genres': ", ".join(g.get('name', '') for g in data.get('genres', []) if g.get('name')),
                'cast': ", ".join(c.get('name', '') for c in data.get('credits', {}).get('cast', [])[:5] if c.get('name')),
                'tagline': data.get('tagline') or "",
                'description': description,
                'voteCount': data.get('vote_count') or 0,
                'providers': self._providers_text(data),
                'linkUrl': self._trailer_url(data),
                'linkLabel': 'Fragmanı İzle',
                'similar': self._parse_similar(data),
            }
            details.update(self._details_extra(data))
            return details
        except (ApiError, RateLimitError) as e:
            logger.warning(f"{self.LABEL} detay hatası: {e}")
            return {}
        except Exception as e:
            logger.error(f"{self.LABEL} detay beklenmeyen hata: {e}")
            return {}
