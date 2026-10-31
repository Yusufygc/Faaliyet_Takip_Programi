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

    def get_personal(self, category, seeds) -> list:
        """Kullanıcının yüksek puan verdiği başlıklara (tohum) göre öneri; Kitap desteklenmez."""
        if not seeds:
            return []
        service = {'Film': self._movies, 'Dizi': self._series, 'Oyun': self._games}.get(category)
        return service.fetch_personal(seeds) if service else []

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

    def get_random_recommendation(self, category=None, show_adult=False):
        if not category:
            category = random.choice(['Film', 'Dizi', 'Oyun', 'Kitap'])

        period = random.choice(['all_time_best', 'must_see', 'cult_classics', 'hidden_gems'])

        try:
            flt = {"show_adult": show_adult}
            page1 = self._clean(self.get_recommendations(category, period, None, 1, False, flt), show_adult)
            if not page1:
                logger.error(f"Random öneri bulunamadı: {category}/{period}")
                return None

            # Sabit ITEMS_PER_PAGE bağımlılığı kaldırıldı. Gerçek dönen öğe
            # sayısına bakarak sayfa varlığını dinamik kontrol et: >= 10 ise
            # (en kısıtlı servislerin bile tam sayfa boyutu) sayfa 2/3 dene.
            pages = {1: page1}
            if len(page1) >= 10:
                p2 = self._clean(self.get_recommendations(category, period, None, 2, False, flt), show_adult)
                if p2:
                    pages[2] = p2
                    p3 = self._clean(self.get_recommendations(category, period, None, 3, False, flt), show_adult)
                    if p3:
                        pages[3] = p3

            page = random.choice(list(pages.keys()))
            selected = random.choice(pages[page])
            selected['random_category'] = category
            selected['random_period'] = period
            return selected
        except Exception as e:
            logger.error(f"Random recommendation error: {e}")
            return None
