# services/api_service.py
"""
Öneri servisleri için facade.
RecommendationController bu sınıfı kullanır; iç implementasyon değişebilir.
"""
import random
from logger_setup import logger
from services.movie_api_service import MovieApiService
from services.series_api_service import SeriesApiService
from services.game_api_service import GameApiService
from services.book_api_service import BookApiService
from services.discover_filters import DiscoverFilters


class ApiService:
    def __init__(self):
        self._movies = MovieApiService()
        self._series = SeriesApiService()
        self._games = GameApiService()
        self._books = BookApiService()

    def _service(self, category):
        return {'Film': self._movies, 'Dizi': self._series, 'Oyun': self._games, 'Kitap': self._books}.get(category)

    def get_recommendations(self, category, period, genres=None, page=1, is_turkish=False, filters=None) -> list:
        """Dönem/tür/sayfa ile öneri listesi.

        `genres`: API değerleri listesi (TMDB kimliği, RAWG slug'ı, Open Library konusu). `filters`:
        {"platform", "year_range", "anime", "genre_mode", "show_adult"} (bkz. DiscoverFilters)."""
        service = self._service(category)
        if service is None:
            return []
        return service.fetch(period, DiscoverFilters.build(genres, filters), page, is_turkish)

    def get_personal(self, category, seeds, seed_cache=None) -> list:
        """Kullanıcının yüksek puan verdiği başlıklara (tohum) göre öneri."""
        if not seeds:
            return []
        service = self._service(category)
        return service.fetch_personal(seeds, seed_cache=seed_cache) if service else []

    def get_seed_similar(self, category, seed_title, seed_cache=None) -> list:
        """Tek bir tohum başlığına benzer öneriler (vitrin şeridi için)."""
        if not seed_title:
            return []
        service = self._service(category)
        return service.fetch_seed_similar(seed_title, seed_cache=seed_cache) if service else []

    def search(self, category, query, page=1, show_adult=False) -> list:
        """Etkin kategoride başlığa göre arama."""
        query = (query or "").strip()
        service = self._service(category)
        if not query or service is None:
            return []
        return service.search(query, page, show_adult)

    def get_item_details(self, category, item_id) -> dict:
        if category == 'Film':
            return self._movies.fetch_details(item_id)
        elif category == 'Dizi':
            return self._series.fetch_details(item_id)
        elif category == 'Oyun':
            return self._games.fetch_details(item_id)
        elif category == 'Kitap':
            return self._books.fetch_details(item_id)
        return {}

    @staticmethod
    def _clean(items, show_adult):
        """+18 kapalıyken yetişkin işaretli öğeleri çıkarır."""
        return list(items) if show_adult else [it for it in items if not it.get('adult')]

    def get_random_recommendation(
        self,
        category=None,
        show_adult=False,
        period=None,
        genres=None,
        is_turkish=False,
        filters=None,
        exclude_ids=None,
        exclude_titles=None,
    ):
        if not category:
            category = random.choice(['Film', 'Dizi', 'Oyun', 'Kitap'])

        chosen_period = period if period and period != 'for_you' else random.choice(
            ['all_time_best', 'must_see', 'cult_classics', 'hidden_gems']
        )
        excluded_ids = {str(x) for x in (exclude_ids or ())}
        excluded_titles = set(exclude_titles or ())

        def _eligible(items):
            from utils import norm_key

            cleaned = self._clean(items, show_adult)
            if excluded_ids:
                cleaned = [it for it in cleaned if str(it.get('id')) not in excluded_ids]
            if excluded_titles:
                cleaned = [
                    it for it in cleaned
                    if norm_key(category, str(it.get('title') or it.get('name') or '')) not in excluded_titles
                ]
            return cleaned

        try:
            flt = dict(filters or {})
            flt['show_adult'] = show_adult
            page = random.choice([1, 2])
            candidates = _eligible(self.get_recommendations(category, chosen_period, genres, page, is_turkish, flt))
            if not candidates and page != 1:
                candidates = _eligible(self.get_recommendations(category, chosen_period, genres, 1, is_turkish, flt))
            if not candidates:
                logger.error(f"Random öneri bulunamadı: {category}/{chosen_period}")
                return None

            selected = dict(random.choice(candidates))
            selected['random_category'] = category
            selected['random_period'] = chosen_period
            return selected
        except Exception as e:
            logger.error(f"Random recommendation error: {e}")
            return None
