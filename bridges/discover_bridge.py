# bridges/discover_bridge.py
import time
from datetime import datetime

from PySide6.QtCore import QObject, Signal, Slot, Property, QThreadPool, QRunnable, QSettings
from services.api_service import ApiService
from services.recommendation_config import (
    PERIODS, PERIOD_ORDER, PERIOD_NAME_OVERRIDES, PERIOD_EXCLUDED,
    FILM_GENRES, DIZI_GENRES, OYUN_GENRES, KITAP_GENRES, OYUN_PLATFORMS, DECADES, DATE_BASED_PERIODS,
)
from services.recommendation_engine import (
    RecommendationEngine,
    normalize_discover_item,
    KNOWN_CATEGORIES,
)
from constants import KEYRING_APP_NAME, KEYRING_KEY_TMDB, KEYRING_KEY_RAWG
from database.discover_cache import DiscoverCache
from database.repository import ActivityRepository
from services.content_filter import is_adult_text
from database.hidden_repository import HiddenRepository
from database.plan_repository import PlanRepository
from models import Plan
from utils import norm_key
from logger_setup import logger

CACHE_TTL_SEC = 600             # aynı filtre için API sonucu 10 dk bellekte tutulur (Yenile önbelleği atlar)
CACHE_MAX_ENTRIES = 60
DETAIL_CACHE_TTL_SEC = 7 * 24 * 3600
PLAN_FOLDER_NAME = "Keşfet Listem"   # "Plana ekle" kayıtlarının toplandığı Hedefler klasörü
PERSONAL_SEED_COUNT = 3              # "Sana özel": en yüksek puanlı kaç faaliyet tohum alınır
PERSONAL_MIN_RATING = 8              # ... ve tohum için en düşük puan


def sanitize_items(results, category: str) -> list:
    """API sonuçlarını arayüzün beklediği tek biçime çevirir."""
    return [normalize_discover_item(item, category) for item in (results or [])]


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
            logger.error(f"FetchRecommendationsWorker error: {e}", exc_info=True)
            self.callback(False, self.category, [])


class FetchShowcaseWorker(QRunnable):
    """Vitrin şeritlerini arka planda üretir."""

    def __init__(self, engine: RecommendationEngine, category: str, show_adult: bool, hide_owned: bool, force: bool, callback):
        super().__init__()
        self.engine = engine
        self.category = category
        self.show_adult = show_adult
        self.hide_owned = hide_owned
        self.force = force
        self.callback = callback

    def run(self):
        try:
            data = self.engine.build_showcase(
                self.category,
                show_adult=self.show_adult,
                hide_owned=self.hide_owned,
                force=self.force,
            )
            self.callback(True, data)
        except Exception as e:
            logger.error(f"FetchShowcaseWorker error: {e}", exc_info=True)
            self.callback(False, {"tasteSummary": "", "hasProfile": False, "shelves": []})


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
            logger.error(f"FetchDetailsWorker error: {e}", exc_info=True)
            self.callback(False, {})


class RandomRecommendationWorker(QRunnable):
    """Rastgele öneri aramasını arka planda çalıştırır."""

    def __init__(
        self,
        api_service: ApiService,
        category: str,
        callback,
        show_adult: bool = False,
        period: str | None = None,
        genres: list | None = None,
        is_turkish: bool = False,
        filters: dict | None = None,
        exclude_ids: set | None = None,
        exclude_titles: set | None = None,
    ):
        super().__init__()
        self.api_service = api_service
        self.category = category
        self.callback = callback
        self.show_adult = show_adult
        self.period = period
        self.genres = genres
        self.is_turkish = is_turkish
        self.filters = filters
        self.exclude_ids = exclude_ids
        self.exclude_titles = exclude_titles

    def run(self):
        try:
            cat = self.category if self.category != "Tümü" else None
            res = self.api_service.get_random_recommendation(
                cat,
                self.show_adult,
                period=self.period,
                genres=self.genres,
                is_turkish=self.is_turkish,
                filters=self.filters,
                exclude_ids=self.exclude_ids,
                exclude_titles=self.exclude_titles,
            )
            if res:
                cleaned = normalize_discover_item(res, str(res.get("random_category") or self.category))
                self.callback(True, cleaned)
            else:
                self.callback(False, {})
        except Exception as e:
            logger.error(f"RandomRecommendationWorker error: {e}", exc_info=True)
            self.callback(False, {})


class DiscoverBridge(QObject):
    """Keşfet & İçerik Önerileri Köprüsü."""

    recommendationsLoaded = Signal(list)
    itemsAppended = Signal(list)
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
    viewOptionsChanged = Signal()       # sıralama, en düşük puan, platform, hideOwned
    hiddenChanged = Signal()
    notification = Signal(str, str, str)  # type, title, message (Main.qml toast'a bağlar)
    planAdded = Signal()                  # Hedefler sayfasının listeyi tazelemesi için
    plansStateChanged = Signal()          # Kartlardaki "Listem'de" rozetini yeniler
    genresChanged = Signal()              # seçili türler, VE/VEYA, anime, onluk, TR
    showAdultChanged = Signal()
    viewModeChanged = Signal()            # showcase | catalog | search
    showcaseChanged = Signal()
    showcaseLoadingChanged = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._api = ApiService()
        self._thread_pool = QThreadPool.globalInstance()
        self._activity_repo = ActivityRepository()
        self._hidden_repo = HiddenRepository()
        self._plan_repo = PlanRepository()
        self._disk_cache = DiscoverCache()
        self._engine = RecommendationEngine(
            self._api, self._activity_repo, self._hidden_repo, self._plan_repo, self._disk_cache
        )

        self._active_category = "Film"
        self._active_period = "this_month"
        self._active_genres = []         # seçili tür adları (boş = hepsi)
        self._genre_mode = "all"         # all = hepsi (VE), any = herhangi biri (VEYA)
        self._anime = False              # yalnızca Film/Dizi
        self._decade = "Tümü"            # DECADES anahtarı
        self._settings = QSettings()
        self._show_adult = self._settings.value("discover/showAdult", False, type=bool)
        self._hide_owned = self._settings.value("discover/hideOwned", False, type=bool)
        self._is_turkish = False
        self._search_query = ""
        self._sort_mode = "default"      # default | rating | year | title
        self._min_rating = 0.0           # en düşük puan (0 = hepsi)
        self._platform_name = "Tümü"     # yalnızca Oyun
        self._page = 1
        self._is_loading = False
        self._items = []                 # API'den gelen ham liste (gizleme/sıralama gösterimde uygulanır)
        self._has_more = True
        self._is_loading_more = False
        self._is_loading_details = False
        self._request_seq = 0
        self._details_seq = 0
        self._showcase_seq = 0
        self._cache = {}                 # (kategori, ..., sayfa) -> (zaman, sonuçlar)
        self._missing_key = ""           # sonuç boşken eksik API anahtarının adı (TMDB, RAWG ya da boş)
        self._empty_hint = ""            # sonuç boşken özel açıklama (arama / tohum yok)
        self._hidden_cache = {}          # kategori -> gizlenen anahtarlar
        self._owned_cache = None         # norm_key(type, name) seti
        self._plan_titles_cache = None   # norm_key(cat, title) seti

        self._view_mode = "catalog"      # DiscoverView açılışta openShowcase() çağırır
        self._mode_before_search = "showcase"
        self._showcase_shelves = []
        self._taste_summary = ""
        self._has_profile = False
        self._is_loading_showcase = False

    # --- Property Tanımları ---

    @Property(str, notify=viewModeChanged)
    def viewMode(self) -> str:
        return self._view_mode

    @Property(list, notify=showcaseChanged)
    def showcaseShelves(self) -> list:
        return self._visible_showcase_shelves()

    @Property(bool, notify=showcaseLoadingChanged)
    def isLoadingShowcase(self) -> bool:
        return self._is_loading_showcase

    @Property(str, notify=showcaseChanged)
    def tasteSummary(self) -> str:
        return self._taste_summary

    @Property(bool, notify=showcaseChanged)
    def hasProfile(self) -> bool:
        return self._has_profile

    @Property(bool, notify=viewOptionsChanged)
    def hideOwned(self) -> bool:
        return self._hide_owned

    @Property(bool, notify=genresChanged)
    def isTurkish(self) -> bool:
        return self._is_turkish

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

    @Property(list, notify=viewOptionsChanged)
    def activeFilterChips(self) -> list:
        chips = []
        for g in self._active_genres:
            chips.append({"key": f"genre:{g}", "label": g})
        if self._anime and self._active_category in ("Film", "Dizi"):
            chips.append({"key": "anime", "label": "Anime"})
        if self._is_turkish and self._active_category != "Oyun":
            chips.append({"key": "turkish", "label": "TR Türkçe"})
        if self._decade != "Tümü" and self.yearFilterEnabled:
            chips.append({"key": "decade", "label": self._decade})
        if self._platform_name != "Tümü" and self._active_category == "Oyun":
            chips.append({"key": "platform", "label": self._platform_name})
        if self._min_rating > 0:
            chips.append({"key": "min_rating", "label": f"Min {self._min_rating:g}+"})
        return chips

    @Property(int, notify=viewOptionsChanged)
    def activeFilterCount(self) -> int:
        count = len(self.activeFilterChips)
        if self._sort_mode != "default":
            count += 1
        return count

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

    # --- Kullanıcı önbellekleri (sahip olunanlar, planlar, gizlenenler) ---

    def _hidden_keys(self, category: str) -> set:
        if category not in self._hidden_cache:
            self._hidden_cache[category] = self._hidden_repo.get_keys(category)
        return self._hidden_cache[category]

    def _owned_keys(self) -> set:
        if self._owned_cache is None:
            self._owned_cache = {norm_key(t, n) for t, n in self._activity_repo.get_type_name_pairs()}
        return self._owned_cache

    def _plan_keys(self) -> set:
        if self._plan_titles_cache is None:
            keys = set()
            for plan in self._plan_repo.get_plans():
                raw = (plan.title or "").strip()
                if not raw:
                    continue
                if ":" in raw:
                    prefix, rest = raw.split(":", 1)
                    cat = prefix.strip()
                    if cat in KNOWN_CATEGORIES and rest.strip():
                        keys.add(norm_key(cat, rest.strip()))
                        continue
                for cat in KNOWN_CATEGORIES:
                    keys.add(norm_key(cat, raw))
            self._plan_titles_cache = keys
        return self._plan_titles_cache

    @Slot(str, str, result=bool)
    def isInPlans(self, category: str, title: str) -> bool:
        if not title:
            return False
        return norm_key(category, title) in self._plan_keys()

    @Slot()
    def invalidateUserCaches(self):
        """Faaliyet veya plan değiştiğinde rozet ve 'eklediklerimi gizle' durumlarını yeniler."""
        self._owned_cache = None
        self._plan_titles_cache = None
        self.plansStateChanged.emit()
        self._emit_items()
        self.showcaseChanged.emit()

    # --- Gösterim (gizleme, +18, eklediklerimi gizle, en düşük puan, sıralama) ---

    def _visible_items(self) -> list:
        return self._filter_items(self._items)

    def _filter_items(self, raw_items: list) -> list:
        hidden = self._hidden_keys(self._active_category)
        owned = self._owned_keys() if self._hide_owned else None
        items = [it for it in raw_items if str(it.get("id")) not in hidden]
        if not self._show_adult:
            items = [it for it in items if not it.get("adult")]
        if owned is not None:
            items = [it for it in items if norm_key(self._active_category, it.get("title") or "") not in owned]
        if self._min_rating > 0:
            items = [it for it in items if it["rating"] >= self._min_rating]
        if self._sort_mode == "rating":
            items.sort(key=lambda it: -it["rating"])
        elif self._sort_mode == "year":
            items.sort(key=lambda it: it["year"] or "0", reverse=True)
        elif self._sort_mode == "title":
            items.sort(key=lambda it: it["title"].casefold())
        return items

    def _visible_showcase_shelves(self) -> list:
        hidden = self._hidden_keys(self._active_category)
        owned = self._owned_keys() if self._hide_owned else None
        visible = []
        for shelf in self._showcase_shelves:
            items = []
            for it in shelf.get("items") or []:
                if str(it.get("id")) in hidden:
                    continue
                if not self._show_adult and it.get("adult"):
                    continue
                if owned is not None and norm_key(self._active_category, it.get("title") or "") in owned:
                    continue
                items.append(it)
            if not items:
                continue
            visible.append({
                "id": shelf["id"],
                "title": shelf["title"],
                "subtitle": shelf.get("subtitle") or "",
                "targetPeriod": shelf.get("targetPeriod") or "",
                "items": items,
            })
        return visible

    def _emit_items(self) -> None:
        self.recommendationsLoaded.emit(self._visible_items())

    def _set_view_mode(self, mode: str) -> None:
        if mode != self._view_mode:
            self._view_mode = mode
            self.viewModeChanged.emit()

    # --- Önbellek & eksik anahtar yardımcıları ---

    def _filters(self) -> dict:
        """Servislere iletilen filtre sözlüğü."""
        category = self._active_category
        return {
            "platform": OYUN_PLATFORMS.get(self._platform_name) if category == "Oyun" else None,
            "year_range": DECADES.get(self._decade) if self.yearFilterEnabled else None,
            "anime": self._anime and category in ("Film", "Dizi"),
            "genre_mode": self._genre_mode,
            "show_adult": self._show_adult,
            "min_rating": self._min_rating,
            "sort_mode": self._sort_mode,
        }

    def _cache_key(self, genre_values, page: int) -> tuple:
        f = self._filters()
        return (
            self._active_category, self._active_period, tuple(genre_values), self._is_turkish,
            f["platform"], f["year_range"], f["anime"], f["genre_mode"], f["show_adult"],
            f["min_rating"], f["sort_mode"], self._search_query, page,
        )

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

    # --- Slotlar: Vitrin & Katalog Geçişi ---

    @Slot()
    @Slot(bool)
    def openShowcase(self, force: bool = False):
        """'Sana Özel' vitrin görünümünü açar ve şeritleri arka planda yükler."""
        if self._search_query:
            self._search_query = ""
            self.searchQueryChanged.emit()
        self._mode_before_search = "showcase"
        self._set_view_mode("showcase")

        self._showcase_seq += 1
        req_id = self._showcase_seq
        category = self._active_category

        if self._showcase_shelves and self._showcase_shelves[0].get("items"):
            prev_cat = self._showcase_shelves[0]["items"][0].get("category")
            if prev_cat and prev_cat != category:
                self._showcase_shelves = []
                self._taste_summary = ""
                self.showcaseChanged.emit()

        self._is_loading_showcase = True
        self.showcaseLoadingChanged.emit(True)

        def on_done(success: bool, data: dict):
            try:
                if req_id != self._showcase_seq:
                    return
                self._is_loading_showcase = False
                self.showcaseLoadingChanged.emit(False)
                if success:
                    shelves = data.get("shelves") or []
                    self._showcase_shelves = shelves
                    self._taste_summary = str(data.get("tasteSummary") or "")
                    self._has_profile = bool(data.get("hasProfile"))
                    self._set_missing_key("" if shelves else self._detect_missing_key())
                    self._set_empty_hint("" if shelves else "Şu an öneri şeridi oluşturulamadı.")
                    self.showcaseChanged.emit()
                else:
                    self._showcase_shelves = []
                    self._set_missing_key(self._detect_missing_key())
                    self.showcaseChanged.emit()
                    self.errorOccurred.emit("Vitrin önerileri yüklenirken hata oluştu.")
            except RuntimeError:
                pass

        worker = FetchShowcaseWorker(self._engine, category, self._show_adult, self._hide_owned, bool(force), on_done)
        self._thread_pool.start(worker)

    @Slot()
    @Slot(str)
    def openCatalog(self, period_key: str = ""):
        """Tam katalog ızgara görünümüne geçer (isteğe bağlı dönem ile)."""
        if self._search_query:
            self._search_query = ""
            self.searchQueryChanged.emit()
        self._mode_before_search = "catalog"
        self._set_view_mode("catalog")
        if period_key and period_key in self._available_period_keys(self._active_category):
            if period_key != self._active_period:
                self._active_period = period_key
                self.periodChanged.emit()
                self.viewOptionsChanged.emit()
        self.fetchRecommendations()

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
        if self._view_mode == "showcase":
            self.openShowcase(force=True)
        else:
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
                    return
                self._is_loading = False
                self.loadingChanged.emit(False)
                if success:
                    self._cache_put(cache_key, results)
                    self._set_missing_key("" if results else self._detect_missing_key())
                    self._set_empty_hint("" if self._filter_items(results) else self._empty_hint_for(seeds))
                    if single_page and self._has_more:
                        self._has_more = False
                        self.hasMoreChanged.emit()
                    self._items = results
                    self._emit_items()
                else:
                    self._items = []
                    self._emit_items()
                    self.errorOccurred.emit("İçerikler yüklenirken API hatası oluştu.")
            except RuntimeError:
                pass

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
                    return
                self._is_loading_more = False
                self.isLoadingMoreChanged.emit(False)
                if success and results:
                    self._cache_put(cache_key, results)
                    self._page = next_page
                    known = {str(it.get("id")) for it in self._items}
                    new_raw = [r for r in results if str(r.get("id")) not in known]
                    if not new_raw:
                        self._has_more = False
                        self.hasMoreChanged.emit()
                        return
                    self._items = self._items + new_raw
                    if self._sort_mode == "default":
                        self.itemsAppended.emit(self._filter_items(new_raw))
                    else:
                        self._emit_items()
                else:
                    self._has_more = False
                    self.hasMoreChanged.emit()
            except RuntimeError:
                pass

        cached = self._cache_get(cache_key)
        if cached is not None:
            on_done(True, self._active_category, cached)
            return
        self._thread_pool.start(FetchRecommendationsWorker(self._active_category, fetch_fn, on_done))

    @Slot(str, "QVariant")
    def fetchItemDetails(self, category: str, item_id):
        """Tek bir öğe için zenginleştirilmiş detay bilgisini (disk önbellekli) arka planda çeker."""
        if item_id is None or str(item_id).startswith("plan_"):
            self.itemDetailsLoaded.emit({})
            return

        cache_key = f"detail:{category}:{item_id}"
        cached = self._disk_cache.get(cache_key)
        if isinstance(cached, dict) and cached:
            self._details_seq += 1
            self._is_loading_details = False
            self.isLoadingDetailsChanged.emit(False)
            self.itemDetailsLoaded.emit(cached)
            return

        self._is_loading_details = True
        self.isLoadingDetailsChanged.emit(True)

        self._details_seq += 1
        request_id = self._details_seq

        def on_done(success: bool, details: dict):
            try:
                if request_id != self._details_seq:
                    return
                self._is_loading_details = False
                self.isLoadingDetailsChanged.emit(False)
                if success:
                    if details:
                        self._disk_cache.set(cache_key, details, DETAIL_CACHE_TTL_SEC)
                    self.itemDetailsLoaded.emit(details)
            except RuntimeError:
                pass

        worker = FetchDetailsWorker(self._api, category, item_id, on_done)
        self._thread_pool.start(worker)

    # --- Filtre & Mod Slotları ---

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
            if self._view_mode == "showcase":
                self.openShowcase()
            else:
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
            self.viewOptionsChanged.emit()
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
            self.viewOptionsChanged.emit()
            self.fetchRecommendations()

    @Slot(str)
    def setDecade(self, name: str):
        if name in DECADES and name != self._decade:
            self._decade = name
            self._page = 1
            self.genresChanged.emit()
            self.viewOptionsChanged.emit()
            if self.yearFilterEnabled:
                self.fetchRecommendations()

    @Slot(bool)
    def setShowAdult(self, enabled: bool):
        """+18 (porno/hentai) içeriği göster/gizle; seçim kalıcıdır, liste/vitrin yenilenir."""
        if bool(enabled) != self._show_adult:
            self._show_adult = bool(enabled)
            self._settings.setValue("discover/showAdult", self._show_adult)
            self._page = 1
            self.showAdultChanged.emit()
            if self._view_mode == "showcase":
                self.openShowcase()
            else:
                self.fetchRecommendations()

    @Slot(bool)
    def setHideOwned(self, enabled: bool):
        """Zaten faaliyetlere eklenmiş yapımları Keşfet'ten gizle (kalıcı)."""
        val = bool(enabled)
        if val != self._hide_owned:
            self._hide_owned = val
            self._settings.setValue("discover/hideOwned", val)
            self.viewOptionsChanged.emit()
            self._emit_items()
            self.showcaseChanged.emit()

    @Slot(bool)
    def setTurkishOnly(self, turkish_only: bool):
        val = bool(turkish_only)
        if self._is_turkish != val:
            self._is_turkish = val
            self._page = 1
            self.genresChanged.emit()
            self.viewOptionsChanged.emit()
            self.fetchRecommendations()

    @Slot(str)
    def setSearchQuery(self, query: str):
        """Etkin kategoride başlığa göre arama; boş metin önceki görünüme döner."""
        query = (query or "").strip()
        if query != self._search_query:
            was_searching = bool(self._search_query)
            self._search_query = query
            self._page = 1
            if query and not was_searching:
                self._mode_before_search = self._view_mode
                self._set_view_mode("search")
            elif not query and was_searching:
                target_mode = self._mode_before_search if self._mode_before_search in ("showcase", "catalog") else "catalog"
                self._set_view_mode(target_mode)
            self.searchQueryChanged.emit()
            self.viewOptionsChanged.emit()
            if not query and self._view_mode == "showcase":
                self.openShowcase()
            else:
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

    @Slot(str)
    def removeFilterChip(self, key: str):
        if key.startswith("genre:"):
            target = key[6:]
            self.setGenres([g for g in self._active_genres if g != target])
        elif key == "anime":
            self.setAnime(False)
        elif key == "turkish":
            self.setTurkishOnly(False)
        elif key == "decade":
            self.setDecade("Tümü")
        elif key == "platform":
            self.setPlatform("Tümü")
        elif key == "min_rating":
            self.setMinRating(0.0)

    @Slot()
    def clearAllFilters(self):
        changed_api = bool(
            self._active_genres or self._anime or self._is_turkish
            or self._decade != "Tümü" or self._platform_name != "Tümü"
        )
        self._active_genres = []
        self._anime = False
        self._is_turkish = False
        self._decade = "Tümü"
        self._platform_name = "Tümü"
        self._min_rating = 0.0
        self._sort_mode = "default"
        self._page = 1
        self.genresChanged.emit()
        self.viewOptionsChanged.emit()
        if changed_api and self._view_mode != "showcase":
            self.fetchRecommendations()
        else:
            self._emit_items()

    # --- Gizleme ("İlgilenmiyorum") ---

    @Slot(str, "QVariant", str)
    def hideItem(self, category: str, item_id, title: str):
        if item_id is None or str(item_id) == "" or str(item_id).startswith("plan_"):
            self.notification.emit("warning", "Gizlenemedi", "Bu içeriğin kimliği bilinmiyor.")
            return
        if self._hidden_repo.add(category, str(item_id), title):
            self._hidden_cache.pop(category, None)
            self.hiddenChanged.emit()
            self._emit_items()
            self.showcaseChanged.emit()
            self.notification.emit(
                "info", "Gizlendi", f"'{title}' önerilerden gizlendi. Geri almak için Ayarlar → Keşfet Tercihleri."
            )

    @Slot()
    def clearHidden(self):
        if self._hidden_repo.clear():
            self._hidden_cache.clear()
            self.hiddenChanged.emit()
            self._emit_items()
            self.showcaseChanged.emit()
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
            self.notification.emit("warning", "Zaten listende", f"'{title}' Listem > {PLAN_FOLDER_NAME} içinde var.")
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
            self.notification.emit("error", "Hata", "Listeye eklenirken bir sorun oluştu.")
            return False
        self._plan_titles_cache = None
        self.plansStateChanged.emit()
        self.notification.emit("success", "Listeye eklendi", f"'{title}' Listem > {PLAN_FOLDER_NAME} klasörüne eklendi.")
        self.planAdded.emit()
        return True

    @Slot(str)
    @Slot(str, bool)
    def getRandomRecommendation(self, category: str = "Tümü", from_watchlist: bool = False):
        """Rastgele öneri bulur (from_watchlist=True ise Listem'deki bekleyenlerden seçer)."""
        if from_watchlist:
            picked = self._engine.pick_watchlist_random(category)
            if picked:
                self.randomRecommendationFound.emit(picked)
            else:
                self.notification.emit("info", "Listem boş", "Listem'de bekleyen bir içerik bulunmuyor.")
            return

        self._is_loading = True
        self.loadingChanged.emit(True)

        target_cat = self._active_category if category == "Tümü" else category
        use_filters = self._view_mode == "catalog" and target_cat == self._active_category
        period = self._active_period if use_filters else None
        genres = self._genre_values() if use_filters else None
        is_turkish = self._is_turkish if use_filters else False
        filters = self._filters() if use_filters else {"show_adult": self._show_adult}
        exclude_ids = set(self._hidden_keys(target_cat))
        exclude_titles = set(self._owned_keys()) if self._hide_owned else set()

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

        worker = RandomRecommendationWorker(
            self._api,
            category,
            on_done,
            show_adult=self._show_adult,
            period=period,
            genres=genres,
            is_turkish=is_turkish,
            filters=filters,
            exclude_ids=exclude_ids,
            exclude_titles=exclude_titles,
        )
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
