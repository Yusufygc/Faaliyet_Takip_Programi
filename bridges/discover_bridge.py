# bridges/discover_bridge.py
import time

from PySide6.QtCore import QObject, Signal, Slot, Property, QThreadPool, QRunnable
from services.api_service import ApiService
from services.recommendation_config import (
    PERIODS, PERIOD_ORDER, PERIOD_NAME_OVERRIDES, PERIOD_EXCLUDED,
    FILM_GENRES, DIZI_GENRES, OYUN_GENRES, KITAP_GENRES,
)
from constants import KEYRING_APP_NAME, KEYRING_KEY_TMDB, KEYRING_KEY_RAWG
from logger_setup import logger

CACHE_TTL_SEC = 600   # aynı filtre için API sonucu 10 dk bellekte tutulur (Yenile önbelleği atlar)
CACHE_MAX_ENTRIES = 60


class FetchRecommendationsWorker(QRunnable):
    """API isteklerini arka planda çalıştırır."""

    def __init__(self, api_service: ApiService, category: str, period: str, genre, page: int, is_turkish: bool, callback):
        super().__init__()
        self.api_service = api_service
        self.category = category
        self.period = period
        self.genre = genre
        self.page = page
        self.is_turkish = is_turkish
        self.callback = callback

    def run(self):
        try:
            results = self.api_service.get_recommendations(
                category=self.category,
                period=self.period,
                genre=self.genre,
                page=self.page,
                is_turkish=self.is_turkish
            )
            # Poster ve veri temizliği
            sanitized = []
            for item in (results or []):
                p_url = str(item.get("poster") or item.get("image") or item.get("poster_path") or item.get("cover") or "")
                if p_url and p_url.startswith("/") and not p_url.startswith("http"):
                    p_url = f"https://image.tmdb.org/t/p/w500{p_url}"
                sanitized.append({
                    "title": str(item.get("title") or item.get("name") or "İsimsiz"),
                    "category": self.category,
                    "poster": p_url,
                    "image": p_url,
                    "rating": float(item.get("rating") or item.get("vote_average") or 0.0),
                    "year": str(item.get("year") or item.get("release_date") or item.get("date") or "")[:4],
                    "overview": str(item.get("overview") or item.get("description") or "Açıklama bulunmuyor."),
                    "genre": str(item.get("genre") or ""),
                    "id": item.get("id")
                })
            self.callback(True, self.category, sanitized)
        except Exception as e:
            logger.error(f"FetchRecommendationsWorker error: {e}")
            self.callback(False, self.category, [])


class FetchDetailsWorker(QRunnable):
    """Tek bir öğe için zenginleştirilmiş detay bilgisini arka planda çeker."""

    def __init__(self, api_service: ApiService, category: str, item_id, callback):
        super().__init__()
        self.api_service = api_service
        self.category = category
        self.item_id = item_id
        self.callback = callback

    def run(self):
        try:
            details = self.api_service.get_item_details(self.category, self.item_id) or {}
            self.callback(True, details)
        except Exception as e:
            logger.error(f"FetchDetailsWorker error: {e}")
            self.callback(False, {})


class RandomRecommendationWorker(QRunnable):
    """Rastgele öneri aramasını arka planda çalıştırır."""

    def __init__(self, api_service: ApiService, category: str, callback):
        super().__init__()
        self.api_service = api_service
        self.category = category
        self.callback = callback

    def run(self):
        try:
            cat = self.category if self.category != "Tümü" else None
            res = self.api_service.get_random_recommendation(cat)
            if res:
                p_url = str(res.get("poster") or res.get("image") or res.get("poster_path") or res.get("cover") or "")
                if p_url and p_url.startswith("/") and not p_url.startswith("http"):
                    p_url = f"https://image.tmdb.org/t/p/w500{p_url}"
                cleaned = {
                    "title": str(res.get("title") or res.get("name") or "İsimsiz"),
                    "category": str(res.get("random_category") or self.category),
                    "poster": p_url,
                    "image": p_url,
                    "rating": float(res.get("rating") or res.get("vote_average") or 0.0),
                    "year": str(res.get("year") or res.get("release_date") or res.get("date") or "")[:4],
                    "overview": str(res.get("overview") or res.get("description") or "Açıklama bulunmuyor."),
                    "genre": str(res.get("genre") or "")
                }
                self.callback(True, cleaned)
            else:
                self.callback(False, {})
        except Exception as e:
            logger.error(f"RandomRecommendationWorker error: {e}")
            self.callback(False, {})


class DiscoverBridge(QObject):
    """Keşfet & İçerik Önerileri Köprüsü."""

    recommendationsLoaded = Signal(list)
    randomRecommendationFound = Signal(dict)
    loadingChanged = Signal(bool)
    categoryChanged = Signal()
    errorOccurred = Signal(str)
    hasMoreChanged = Signal()
    isLoadingMoreChanged = Signal(bool)
    itemDetailsLoaded = Signal(dict)
    isLoadingDetailsChanged = Signal(bool)
    periodChanged = Signal()
    missingKeyChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._api = ApiService()
        self._thread_pool = QThreadPool.globalInstance()

        self._active_category = "Film"
        self._active_period = "this_month"
        self._active_genre_name = "Tümü"
        self._is_turkish = False
        self._page = 1
        self._is_loading = False
        self._items = []
        self._has_more = True
        self._is_loading_more = False
        self._is_loading_details = False
        self._request_seq = 0
        self._details_seq = 0
        self._cache = {}          # (kategori, dönem, tür, tr, sayfa) -> (zaman, sonuçlar)
        self._missing_key = ""    # sonuç boşken eksik API anahtarının adı (TMDB, RAWG ya da boş)

    # --- Property Tanımları ---

    @Property(list, notify=recommendationsLoaded)
    def items(self) -> list:
        return self._items

    @Property(bool, notify=loadingChanged)
    def isLoading(self) -> bool:
        return self._is_loading

    @Property(str, notify=categoryChanged)
    def activeCategory(self) -> str:
        return self._active_category

    @Property(list, notify=categoryChanged)
    def availableGenres(self) -> list:
        return self.getGenresForCategory(self._active_category)

    @Property(bool, notify=hasMoreChanged)
    def hasMore(self) -> bool:
        return self._has_more

    @Property(bool, notify=isLoadingMoreChanged)
    def isLoadingMore(self) -> bool:
        return self._is_loading_more

    @Property(bool, notify=isLoadingDetailsChanged)
    def isLoadingDetails(self) -> bool:
        return self._is_loading_details

    def _available_period_keys(self, category: str) -> list:
        excluded = PERIOD_EXCLUDED.get(category, ())
        return [k for k in PERIOD_ORDER if k in PERIODS and k not in excluded]

    @Property(list, notify=categoryChanged)
    def periods(self) -> list:
        """Etkin kategoriye uygun dönemler (adlar kategoriye göre uyarlanır)."""
        names = PERIOD_NAME_OVERRIDES.get(self._active_category, {})
        return [
            {"key": k, "name": names.get(k, PERIODS[k]["name"]), "description": PERIODS[k]["description"]}
            for k in self._available_period_keys(self._active_category)
        ]

    @Property(str, notify=periodChanged)
    def activePeriod(self) -> str:
        return self._active_period

    @Property(str, notify=missingKeyChanged)
    def missingKey(self) -> str:
        return self._missing_key

    # --- Önbellek & eksik anahtar yardımcıları ---

    def _cache_key(self, genre_val, page: int) -> tuple:
        return (self._active_category, self._active_period, genre_val, self._is_turkish, page)

    def _cache_get(self, key: tuple):
        entry = self._cache.get(key)
        if entry and time.monotonic() - entry[0] < CACHE_TTL_SEC:
            return entry[1]
        return None

    def _cache_put(self, key: tuple, results: list) -> None:
        if not results:
            return
        if len(self._cache) >= CACHE_MAX_ENTRIES:
            oldest = min(self._cache, key=lambda k: self._cache[k][0])
            del self._cache[oldest]
        self._cache[key] = (time.monotonic(), results)

    def _detect_missing_key(self) -> str:
        required = {
            "Film": ("TMDB", KEYRING_KEY_TMDB),
            "Dizi": ("TMDB", KEYRING_KEY_TMDB),
            "Oyun": ("RAWG", KEYRING_KEY_RAWG),
        }.get(self._active_category)
        if required is None:
            return ""
        try:
            import keyring
            return "" if keyring.get_password(KEYRING_APP_NAME, required[1]) else required[0]
        except Exception:
            return ""

    def _set_missing_key(self, name: str) -> None:
        if name != self._missing_key:
            self._missing_key = name
            self.missingKeyChanged.emit()

    # --- Slotlar: Veri Çekme ---

    @Slot()
    def fetchRecommendations(self):
        """Mevcut ayarlarla içerik önerilerini getirir (taze önbellek varsa API'ye gitmez)."""
        self._fetch(force=False)

    @Slot()
    def refresh(self):
        """Yenile: önbelleği atlayıp API'den baştan çeker."""
        self._fetch(force=True)

    def _fetch(self, force: bool):
        self._page = 1
        self._has_more = True
        self.hasMoreChanged.emit()
        self._is_loading_more = False
        self.isLoadingMoreChanged.emit(False)

        self._request_seq += 1
        request_id = self._request_seq

        self._is_loading = True
        self.loadingChanged.emit(True)

        genre_val = self._get_genre_value(self._active_category, self._active_genre_name)
        cache_key = self._cache_key(genre_val, 1)

        def on_done(success: bool, category: str, results: list):
            try:
                if request_id != self._request_seq:
                    return  # Bu arada yeni bir istek başladı, bu yanıt artık geçersiz
                self._is_loading = False
                self.loadingChanged.emit(False)
                if success:
                    self._cache_put(cache_key, results)
                    self._set_missing_key("" if results else self._detect_missing_key())
                    self._items = results
                    self.recommendationsLoaded.emit(results)
                else:
                    self._items = []
                    self.recommendationsLoaded.emit([])
                    self.errorOccurred.emit("İçerikler yüklenirken API hatası oluştu.")
            except RuntimeError:
                pass  # Bridge closed during background worker

        worker = FetchRecommendationsWorker(
            self._api,
            self._active_category,
            self._active_period,
            genre_val,
            self._page,
            self._is_turkish,
            on_done
        )
        cached = None if force else self._cache_get(cache_key)
        if cached is not None:
            on_done(True, self._active_category, cached)
            return
        self._thread_pool.start(worker)

    @Slot()
    def loadMore(self):
        """Mevcut ayarlarla bir sonraki API sayfasını çekip listeye ekler."""
        if self._is_loading or self._is_loading_more or not self._has_more:
            return

        self._is_loading_more = True
        self.isLoadingMoreChanged.emit(True)

        genre_val = self._get_genre_value(self._active_category, self._active_genre_name)
        next_page = self._page + 1
        request_id = self._request_seq
        cache_key = self._cache_key(genre_val, next_page)

        def on_done(success: bool, category: str, results: list):
            try:
                if request_id != self._request_seq:
                    return  # Bu arada kategori/filtre değişti, bu sayfa artık geçersiz
                self._is_loading_more = False
                self.isLoadingMoreChanged.emit(False)
                if success and results:
                    self._cache_put(cache_key, results)
                    self._page = next_page
                    self._items = self._items + results
                    self.recommendationsLoaded.emit(self._items)
                else:
                    self._has_more = False
                    self.hasMoreChanged.emit()
            except RuntimeError:
                pass  # Bridge closed during background worker

        worker = FetchRecommendationsWorker(
            self._api,
            self._active_category,
            self._active_period,
            genre_val,
            next_page,
            self._is_turkish,
            on_done
        )
        cached = self._cache_get(cache_key)
        if cached is not None:
            on_done(True, self._active_category, cached)
            return
        self._thread_pool.start(worker)

    @Slot(str, "QVariant")
    def fetchItemDetails(self, category: str, item_id):
        """Tek bir öğe için zenginleştirilmiş detay bilgisini arka planda çeker."""
        self._is_loading_details = True
        self.isLoadingDetailsChanged.emit(True)

        self._details_seq += 1
        request_id = self._details_seq

        def on_done(success: bool, details: dict):
            try:
                if request_id != self._details_seq:
                    return  # Kullanıcı bu arada başka bir öğe açtı, bu yanıt artık geçersiz
                self._is_loading_details = False
                self.isLoadingDetailsChanged.emit(False)
                if success:
                    self.itemDetailsLoaded.emit(details)
            except RuntimeError:
                pass  # Bridge closed during background worker

        worker = FetchDetailsWorker(self._api, category, item_id, on_done)
        self._thread_pool.start(worker)

    @Slot(str)
    def setCategory(self, category: str):
        if self._active_category != category:
            self._active_category = category
            self._active_genre_name = "Tümü"
            self._page = 1
            if self._active_period not in self._available_period_keys(category):
                self._active_period = self._available_period_keys(category)[0]
                self.periodChanged.emit()
            self.categoryChanged.emit()
            self.fetchRecommendations()

    @Slot(str)
    def setPeriod(self, period_key: str):
        if self._active_period != period_key:
            self._active_period = period_key
            self._page = 1
            self.periodChanged.emit()
            self.fetchRecommendations()

    @Slot(str)
    def setGenre(self, genre_name: str):
        if self._active_genre_name != genre_name:
            self._active_genre_name = genre_name
            self._page = 1
            self.fetchRecommendations()

    @Slot(bool)
    def setTurkishOnly(self, turkish_only: bool):
        if self._is_turkish != turkish_only:
            self._is_turkish = turkish_only
            self._page = 1
            self.fetchRecommendations()

    @Slot(str)
    def getRandomRecommendation(self, category: str = "Tümü"):
        """🎲 Rastgele öneri bulur."""
        self._is_loading = True
        self.loadingChanged.emit(True)

        def on_done(success: bool, result: dict):
            try:
                self._is_loading = False
                self.loadingChanged.emit(False)
                if success and result:
                    self.randomRecommendationFound.emit(result)
                else:
                    self.errorOccurred.emit("Rastgele öneri bulunamadı. Lütfen tekrar deneyin.")
            except RuntimeError:
                pass

        worker = RandomRecommendationWorker(self._api, category, on_done)
        self._thread_pool.start(worker)

    @Slot(str, result=list)
    def getGenresForCategory(self, category: str) -> list:
        if category == "Film":
            return list(FILM_GENRES.keys())
        elif category == "Dizi":
            return list(DIZI_GENRES.keys())
        elif category == "Oyun":
            return list(OYUN_GENRES.keys())
        elif category == "Kitap":
            return list(KITAP_GENRES.keys())
        return ["Tümü"]

    def _get_genre_value(self, category: str, genre_name: str):
        if genre_name == "Tümü" or not genre_name:
            return None
        if category == "Film":
            return FILM_GENRES.get(genre_name)
        elif category == "Dizi":
            return DIZI_GENRES.get(genre_name)
        elif category == "Oyun":
            return OYUN_GENRES.get(genre_name)
        elif category == "Kitap":
            return KITAP_GENRES.get(genre_name)
        return None
