# bridges/discover_bridge.py
import time
from datetime import datetime

from PySide6.QtCore import QObject, Signal, Slot, Property, QThreadPool, QRunnable, QSettings
from services.api_service import ApiService
from services.recommendation_config import (
    PERIODS, PERIOD_ORDER, PERIOD_NAME_OVERRIDES, PERIOD_EXCLUDED,
    FILM_GENRES, DIZI_GENRES, OYUN_GENRES, KITAP_GENRES, OYUN_PLATFORMS, DECADES, DATE_BASED_PERIODS,
)
from constants import KEYRING_APP_NAME, KEYRING_KEY_TMDB, KEYRING_KEY_RAWG
from database.repository import ActivityRepository
from services.content_filter import is_adult_text
from database.hidden_repository import HiddenRepository
from database.plan_repository import PlanRepository
from models import Plan
from utils import norm_key
from logger_setup import logger

CACHE_TTL_SEC = 600   # aynı filtre için API sonucu 10 dk bellekte tutulur (Yenile önbelleği atlar)
CACHE_MAX_ENTRIES = 60
PLAN_FOLDER_NAME = "Keşfet Listem"   # "Plana ekle" kayıtlarının toplandığı Hedefler klasörü
PERSONAL_SEED_COUNT = 3              # "Sana özel": en yüksek puanlı kaç faaliyet tohum alınır
PERSONAL_MIN_RATING = 8              # ... ve tohum için en düşük puan


def _poster_url(item: dict) -> str:
    url = str(item.get("poster") or item.get("image") or item.get("poster_path") or item.get("cover") or "")
    if url and url.startswith("/") and not url.startswith("http"):
        url = f"https://image.tmdb.org/t/p/w500{url}"
    return url


def sanitize_items(results, category: str) -> list:
    """API sonuçlarını arayüzün beklediği tek biçime çevirir."""
    sanitized = []
    for item in (results or []):
        p_url = _poster_url(item)
        sanitized.append({
            "title": str(item.get("title") or item.get("name") or "İsimsiz"),
            "category": category,
            "poster": p_url,
            "image": p_url,
            "rating": float(item.get("rating") or item.get("vote_average") or 0.0),
            "year": str(item.get("year") or item.get("release_date") or item.get("date") or "")[:4],
            "overview": str(item.get("overview") or item.get("description") or "Açıklama bulunmuyor."),
            "genre": str(item.get("genre") or ""),
            "id": item.get("id"),
            "adult": bool(item.get("adult")),
        })
    return sanitized


class FetchRecommendationsWorker(QRunnable):
    """Öneri/arama isteğini (`fetch_fn`) arka planda çalıştırır."""

    def __init__(self, category: str, fetch_fn, callback):
        super().__init__()
        self.category = category
        self.fetch_fn = fetch_fn
        self.callback = callback

    def run(self):
        try:
            self.callback(True, self.category, sanitize_items(self.fetch_fn(), self.category))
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

    def __init__(self, api_service: ApiService, category: str, callback, show_adult: bool = False):
        super().__init__()
        self.api_service = api_service
        self.category = category
        self.callback = callback
        self.show_adult = show_adult

    def run(self):
        try:
            cat = self.category if self.category != "Tümü" else None
            res = self.api_service.get_random_recommendation(cat, self.show_adult)
            if res:
                p_url = _poster_url(res)
                cleaned = {
                    "title": str(res.get("title") or res.get("name") or "İsimsiz"),
                    "category": str(res.get("random_category") or self.category),
                    "poster": p_url,
                    "image": p_url,
                    "rating": float(res.get("rating") or res.get("vote_average") or 0.0),
                    "year": str(res.get("year") or res.get("release_date") or res.get("date") or "")[:4],
                    "overview": str(res.get("overview") or res.get("description") or "Açıklama bulunmuyor."),
                    "genre": str(res.get("genre") or ""),
                    "id": res.get("id"),
                    "adult": bool(res.get("adult")),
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
    searchQueryChanged = Signal()
    emptyHintChanged = Signal()
    viewOptionsChanged = Signal()       # sıralama, en düşük puan, platform
    hiddenChanged = Signal()
    notification = Signal(str, str, str)  # type, title, message (Main.qml toast'a bağlar)
    planAdded = Signal()                  # Hedefler sayfasının listeyi tazelemesi için
    genresChanged = Signal()              # seçili türler, VE/VEYA, anime, onluk
    showAdultChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._api = ApiService()
        self._thread_pool = QThreadPool.globalInstance()
        self._activity_repo = ActivityRepository()
        self._hidden_repo = HiddenRepository()
        self._plan_repo = PlanRepository()

        self._active_category = "Film"
        self._active_period = "this_month"
        self._active_genres = []         # seçili tür adları (boş = hepsi)
        self._genre_mode = "all"         # all = hepsi (VE), any = herhangi biri (VEYA)
        self._anime = False              # yalnızca Film/Dizi
        self._decade = "Tümü"            # DECADES anahtarı
        self._settings = QSettings()
        self._show_adult = self._settings.value("discover/showAdult", False, type=bool)  # +18 içerik (varsayılan kapalı)
        self._is_turkish = False
        self._search_query = ""
        self._sort_mode = "default"      # default | rating | year | title (yüklenen sonuçlar üzerinde)
        self._min_rating = 0.0           # yüklenen sonuçlarda en düşük puan (0 = hepsi)
        self._platform_name = "Tümü"     # yalnızca Oyun
        self._page = 1
        self._is_loading = False
        self._items = []                 # API'den gelen ham liste (gizleme/sıralama gösterimde uygulanır)
        self._has_more = True
        self._is_loading_more = False
        self._is_loading_details = False
        self._request_seq = 0
        self._details_seq = 0
        self._cache = {}          # (kategori, dönem, tür, tr, platform, sorgu, sayfa) -> (zaman, sonuçlar)
        self._missing_key = ""    # sonuç boşken eksik API anahtarının adı (TMDB, RAWG ya da boş)
        self._empty_hint = ""     # sonuç boşken özel açıklama (arama / tohum yok)
        self._hidden_cache = {}   # kategori -> gizlenen anahtarlar

    # --- Property Tanımları ---

    @Property(list, notify=recommendationsLoaded)
    def items(self) -> list:
        return self._visible_items()

    @Property(bool, notify=loadingChanged)
    def isLoading(self) -> bool:
        return self._is_loading

    @Property(str, notify=categoryChanged)
    def activeCategory(self) -> str:
        return self._active_category

    @Property(list, notify=categoryChanged)
    def availableGenres(self) -> list:
        return self.getGenresForCategory(self._active_category)

    @Property(list, notify=genresChanged)
    def activeGenres(self) -> list:
        return list(self._active_genres)

    @Property(str, notify=genresChanged)
    def genreMode(self) -> str:
        return self._genre_mode

    @Property(bool, notify=genresChanged)
    def anime(self) -> bool:
        return self._anime

    @Property(str, notify=genresChanged)
    def decade(self) -> str:
        return self._decade

    @Property(list, constant=True)
    def decades(self) -> list:
        return list(DECADES.keys())

    @Property(bool, notify=viewOptionsChanged)
    def yearFilterEnabled(self) -> bool:
        """Onluk yıl filtresi: tarih bazlı dönemlerde, Sana Özel'de ve aramada uygulanmaz."""
        return not self._search_query and self._active_period not in DATE_BASED_PERIODS

    @Property(bool, notify=showAdultChanged)
    def showAdult(self) -> bool:
        return self._show_adult

    @Property(bool, notify=hasMoreChanged)
    def hasMore(self) -> bool:
        return self._has_more

    @Property(bool, notify=isLoadingMoreChanged)
    def isLoadingMore(self) -> bool:
        return self._is_loading_more

    @Property(bool, notify=isLoadingDetailsChanged)
    def isLoadingDetails(self) -> bool:
        return self._is_loading_details

    @Property(str, notify=searchQueryChanged)
    def searchQuery(self) -> str:
        return self._search_query

    @Property(str, notify=emptyHintChanged)
    def emptyHint(self) -> str:
        return self._empty_hint

    @Property(str, notify=viewOptionsChanged)
    def sortMode(self) -> str:
        return self._sort_mode

    @Property(float, notify=viewOptionsChanged)
    def minRating(self) -> float:
        return self._min_rating

    @Property(str, notify=viewOptionsChanged)
    def platform(self) -> str:
        return self._platform_name

    @Property(list, constant=True)
    def platforms(self) -> list:
        return list(OYUN_PLATFORMS.keys())

    @Property(int, notify=hiddenChanged)
    def hiddenCount(self) -> int:
        return self._hidden_repo.count()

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

    # --- Gösterim (gizleme, en düşük puan, sıralama) ---

    def _hidden_keys(self, category: str) -> set:
        if category not in self._hidden_cache:
            self._hidden_cache[category] = self._hidden_repo.get_keys(category)
        return self._hidden_cache[category]

    def _visible_items(self) -> list:
        return self._filter_items(self._items)

    def _filter_items(self, raw_items: list) -> list:
        """Gizlenenleri, +18'i (anahtar kapalıysa), en düşük puanın altındakileri eler ve sıralar."""
        hidden = self._hidden_keys(self._active_category)
        items = [it for it in raw_items if str(it.get("id")) not in hidden]
        if not self._show_adult:
            items = [it for it in items if not it.get("adult")]
        if self._min_rating > 0:
            items = [it for it in items if it["rating"] >= self._min_rating]
        if self._sort_mode == "rating":
            items.sort(key=lambda it: -it["rating"])
        elif self._sort_mode == "year":
            items.sort(key=lambda it: it["year"] or "0", reverse=True)
        elif self._sort_mode == "title":
            items.sort(key=lambda it: it["title"].casefold())
        return items

    def _emit_items(self) -> None:
        self.recommendationsLoaded.emit(self._visible_items())

    # --- Önbellek & eksik anahtar yardımcıları ---

    def _filters(self) -> dict:
        """Servislere iletilen filtre sözlüğü (platform yalnızca Oyun, anime yalnızca Film/Dizi, yıl yalnızca uygun dönemlerde)."""
        category = self._active_category
        return {
            "platform": OYUN_PLATFORMS.get(self._platform_name) if category == "Oyun" else None,
            "year_range": DECADES.get(self._decade) if self.yearFilterEnabled else None,
            "anime": self._anime and category in ("Film", "Dizi"),
            "genre_mode": self._genre_mode,
            "show_adult": self._show_adult,
        }

    def _cache_key(self, genre_values, page: int) -> tuple:
        f = self._filters()
        return (self._active_category, self._active_period, tuple(genre_values), self._is_turkish, f["platform"],
                f["year_range"], f["anime"], f["genre_mode"], f["show_adult"], self._search_query, page)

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

    def _set_empty_hint(self, text: str) -> None:
        if text != self._empty_hint:
            self._empty_hint = text
            self.emptyHintChanged.emit()

    # --- Slotlar: Veri Çekme ---

    def _is_personal(self) -> bool:
        return not self._search_query and PERIODS.get(self._active_period, {}).get("type") == "personal"

    def _build_fetch(self, page: int, genre_val):
        """(fetch_fn, tohumlar): arama, "Sana özel" ya da dönem/tür listesi isteğini kurar."""
        category = self._active_category
        if self._search_query:
            query = self._search_query
            show_adult = self._show_adult

            def run_search():
                results = self._api.search(category, query, page, show_adult)
                if not show_adult and is_adult_text(query):
                    # Arama terimi açık içerik istiyor (ör. "hentai"): API bayraksız kayıtlar da getirir, hepsi işaretlenir
                    for item in results:
                        item["adult"] = True
                return results

            return run_search, []
        if self._is_personal():
            seeds = self._activity_repo.get_top_titles(category, PERSONAL_SEED_COUNT, PERSONAL_MIN_RATING)
            return (lambda: self._personal(category, seeds, page)), seeds
        period, turkish = self._active_period, self._is_turkish
        filters = self._filters()
        return (lambda: self._api.get_recommendations(category, period, genre_val, page, turkish, filters)), []

    def _personal(self, category: str, seeds: list, page: int) -> list:
        """Tohumlara benzer öneriler; kullanıcının zaten eklediği içerik çıkarılır. Tek sayfa."""
        if page > 1 or not seeds:
            return []
        owned = {norm_key(t, n) for t, n in self._activity_repo.get_type_name_pairs()}
        return [r for r in self._api.get_personal(category, seeds) if norm_key(category, r.get("title") or "") not in owned]

    def _empty_hint_for(self, seeds: list) -> str:
        if self._search_query and not self._show_adult and is_adult_text(self._search_query):
            return "Bu arama yetişkin içerik terimi içeriyor; +18 içerik kapalıyken sonuç gösterilmez."
        if self._search_query:
            return f"“{self._search_query}” için sonuç bulunamadı. Farklı bir yazım deneyin."
        if self._is_personal() and not seeds:
            return f"Sana özel öneriler için önce bu türden birkaç faaliyetine {PERSONAL_MIN_RATING} ve üzeri puan ver."
        return ""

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

        genre_val = self._genre_values()
        cache_key = self._cache_key(genre_val, 1)
        fetch_fn, seeds = self._build_fetch(1, genre_val)
        single_page = self._is_personal()

        def on_done(success: bool, category: str, results: list):
            try:
                if request_id != self._request_seq:
                    return  # Bu arada yeni bir istek başladı, bu yanıt artık geçersiz
                self._is_loading = False
                self.loadingChanged.emit(False)
                if success:
                    self._cache_put(cache_key, results)
                    self._set_missing_key("" if results else self._detect_missing_key())
                    # Gizleme/+18 süzmesinden sonra hiçbir şey kalmadıysa da açıklama gösterilir
                    self._set_empty_hint("" if self._filter_items(results) else self._empty_hint_for(seeds))
                    if single_page and self._has_more:
                        self._has_more = False
                        self.hasMoreChanged.emit()
                    self._items = results  # en son atanır: arayüz/okuyucu yarım güncellenmiş durum görmesin
                    self._emit_items()
                else:
                    self._items = []
                    self._emit_items()
                    self.errorOccurred.emit("İçerikler yüklenirken API hatası oluştu.")
            except RuntimeError:
                pass  # Bridge closed during background worker

        cached = None if force else self._cache_get(cache_key)
        if cached is not None:
            on_done(True, self._active_category, cached)
            return
        self._thread_pool.start(FetchRecommendationsWorker(self._active_category, fetch_fn, on_done))

    @Slot()
    def loadMore(self):
        """Mevcut ayarlarla bir sonraki API sayfasını çekip listeye ekler."""
        if self._is_loading or self._is_loading_more or not self._has_more:
            return

        self._is_loading_more = True
        self.isLoadingMoreChanged.emit(True)

        genre_val = self._genre_values()
        next_page = self._page + 1
        request_id = self._request_seq
        cache_key = self._cache_key(genre_val, next_page)
        fetch_fn, _seeds = self._build_fetch(next_page, genre_val)

        def on_done(success: bool, category: str, results: list):
            try:
                if request_id != self._request_seq:
                    return  # Bu arada kategori/filtre değişti, bu sayfa artık geçersiz
                self._is_loading_more = False
                self.isLoadingMoreChanged.emit(False)
                if success and results:
                    self._cache_put(cache_key, results)
                    self._page = next_page
                    known = {str(it.get("id")) for it in self._items}
                    self._items = self._items + [r for r in results if str(r.get("id")) not in known]
                    self._emit_items()
                else:
                    self._has_more = False
                    self.hasMoreChanged.emit()
            except RuntimeError:
                pass  # Bridge closed during background worker

        cached = self._cache_get(cache_key)
        if cached is not None:
            on_done(True, self._active_category, cached)
            return
        self._thread_pool.start(FetchRecommendationsWorker(self._active_category, fetch_fn, on_done))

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
            self._active_genres = []
            self._anime = False
            self._page = 1
            if self._active_period not in self._available_period_keys(category):
                self._active_period = self._available_period_keys(category)[0]
                self.periodChanged.emit()
            self.categoryChanged.emit()
            self.genresChanged.emit()
            self.viewOptionsChanged.emit()
            self.fetchRecommendations()

    @Slot(str)
    def setPeriod(self, period_key: str):
        if self._active_period != period_key:
            self._active_period = period_key
            self._page = 1
            self.periodChanged.emit()
            self.viewOptionsChanged.emit()
            self.fetchRecommendations()

    @Slot("QVariantList")
    def setGenres(self, names):
        """Seçili türler (ad listesi; boş = hepsi). Etkin kategoride olmayan adlar yok sayılır."""
        valid = self.getGenresForCategory(self._active_category)
        chosen = [n for n in dict.fromkeys(str(x) for x in (names or [])) if n in valid]
        if chosen != self._active_genres:
            self._active_genres = chosen
            self._page = 1
            self.genresChanged.emit()
            self.fetchRecommendations()

    @Slot(str)
    def setGenreMode(self, mode: str):
        """all = seçilen türlerin hepsi, any = herhangi biri."""
        if mode in ("all", "any") and mode != self._genre_mode:
            self._genre_mode = mode
            self._page = 1
            self.genresChanged.emit()
            if len(self._active_genres) > 1:
                self.fetchRecommendations()

    @Slot(bool)
    def setAnime(self, enabled: bool):
        if self._active_category in ("Film", "Dizi") and bool(enabled) != self._anime:
            self._anime = bool(enabled)
            self._page = 1
            self.genresChanged.emit()
            self.fetchRecommendations()

    @Slot(str)
    def setDecade(self, name: str):
        if name in DECADES and name != self._decade:
            self._decade = name
            self._page = 1
            self.genresChanged.emit()
            if self.yearFilterEnabled:
                self.fetchRecommendations()

    @Slot(bool)
    def setShowAdult(self, enabled: bool):
        """+18 (porno/hentai) içeriği göster/gizle; seçim kalıcıdır, liste yeniden çekilir."""
        if bool(enabled) != self._show_adult:
            self._show_adult = bool(enabled)
            self._settings.setValue("discover/showAdult", self._show_adult)
            self._page = 1
            self.showAdultChanged.emit()
            self.fetchRecommendations()

    @Slot(bool)
    def setTurkishOnly(self, turkish_only: bool):
        if self._is_turkish != turkish_only:
            self._is_turkish = turkish_only
            self._page = 1
            self.fetchRecommendations()

    @Slot(str)
    def setSearchQuery(self, query: str):
        """Etkin kategoride başlığa göre arama; boş metin normal öneri listesine döner."""
        query = (query or "").strip()
        if query != self._search_query:
            self._search_query = query
            self._page = 1
            self.searchQueryChanged.emit()
            self.viewOptionsChanged.emit()
            self.fetchRecommendations()

    @Slot(str)
    def setSortMode(self, mode: str):
        """Yüklenen sonuçları sıralar: default | rating | year | title."""
        if mode in ("default", "rating", "year", "title") and mode != self._sort_mode:
            self._sort_mode = mode
            self.viewOptionsChanged.emit()
            self._emit_items()

    @Slot(float)
    def setMinRating(self, value: float):
        """Yüklenen sonuçlarda bu puanın altındakileri gizler (0 = hepsi)."""
        if value != self._min_rating:
            self._min_rating = value
            self.viewOptionsChanged.emit()
            self._emit_items()

    @Slot(str)
    def setPlatform(self, name: str):
        """Oyun platformu filtresi (OYUN_PLATFORMS anahtarı); API'den yeniden çeker."""
        if name in OYUN_PLATFORMS and name != self._platform_name:
            self._platform_name = name
            self._page = 1
            self.viewOptionsChanged.emit()
            self.fetchRecommendations()

    # --- Gizleme ("İlgilenmiyorum") ---

    @Slot(str, "QVariant", str)
    def hideItem(self, category: str, item_id, title: str):
        if item_id is None or str(item_id) == "":
            self.notification.emit("warning", "Gizlenemedi", "Bu içeriğin kimliği bilinmiyor.")
            return
        if self._hidden_repo.add(category, str(item_id), title):
            self._hidden_cache.pop(category, None)
            self.hiddenChanged.emit()
            self._emit_items()
            self.notification.emit(
                "info", "Gizlendi", f"'{title}' önerilerden gizlendi. Geri almak için Ayarlar → Gizlenen Öneriler."
            )

    @Slot()
    def clearHidden(self):
        if self._hidden_repo.clear():
            self._hidden_cache.clear()
            self.hiddenChanged.emit()
            self._emit_items()
            self.notification.emit("success", "Gösterildi", "Gizlenen öneriler yeniden listelenecek.")

    # --- Plana ekleme (Hedefler > "Keşfet Listem") ---

    def _ensure_plan_folder(self) -> int:
        for folder in self._plan_repo.get_folders():
            if folder.name == PLAN_FOLDER_NAME:
                return folder.id
        if self._plan_repo.add_folder(PLAN_FOLDER_NAME):
            for folder in self._plan_repo.get_folders():
                if folder.name == PLAN_FOLDER_NAME:
                    return folder.id
        return 0

    @Slot(str, str, result=bool)
    def addToPlans(self, category: str, title: str) -> bool:
        """İçeriği bu yılın hedefi olarak "Keşfet Listem" klasörüne ekler (aynı başlık iki kez eklenmez)."""
        title = (title or "").strip()
        if not title:
            return False
        plan_title = f"{category}: {title}"
        folder_id = self._ensure_plan_folder()
        if folder_id and any(p.title.casefold() == plan_title.casefold() for p in self._plan_repo.get_plans(folder_id=folder_id)):
            self.notification.emit("warning", "Zaten planda", f"'{title}' Hedefler > {PLAN_FOLDER_NAME} içinde var.")
            return False
        plan = Plan(
            id=None,
            title=plan_title,
            description="Keşfet'ten eklendi.",
            scope="yearly",
            year=datetime.now().year,
            month=None,
            status="planned",
            priority="medium",
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            folder_id=folder_id or None,
        )
        if not self._plan_repo.add_plan(plan):
            self.notification.emit("error", "Hata", "Plana eklenirken bir sorun oluştu.")
            return False
        self.notification.emit("success", "Plana eklendi", f"'{title}' Hedefler > {PLAN_FOLDER_NAME} klasörüne eklendi.")
        self.planAdded.emit()
        return True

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

        worker = RandomRecommendationWorker(self._api, category, on_done, self._show_adult)
        self._thread_pool.start(worker)

    def _genre_map(self, category: str) -> dict:
        return {"Film": FILM_GENRES, "Dizi": DIZI_GENRES, "Oyun": OYUN_GENRES, "Kitap": KITAP_GENRES}.get(category, {})

    @Slot(str, result=list)
    def getGenresForCategory(self, category: str) -> list:
        return list(self._genre_map(category).keys())

    def _genre_values(self) -> list:
        """Seçili tür adlarının API değerleri (kimlik / slug / konu)."""
        mapping = self._genre_map(self._active_category)
        return [mapping[name] for name in self._active_genres if name in mapping]
