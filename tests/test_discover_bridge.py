"""DiscoverBridge: önbellek, kategoriye göre dönem listesi, eksik API anahtarı tespiti ve Keşfet'te "zaten ekli" kontrolü."""

from __future__ import annotations

from collections.abc import Callable
import time

from PySide6.QtCore import QCoreApplication
import pytest

from bridges import discover_bridge as db


def _app() -> QCoreApplication:
    return QCoreApplication.instance() or QCoreApplication([])


def wait_for(predicate: Callable[[], bool], timeout: float = 3.0) -> None:
    app = _app()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.processEvents()
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("Beklenen durum zamanında oluşmadı")


class FakeApi:
    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.search_calls: list[tuple] = []
        self.search_adult_flags: list[bool] = []
        self.personal_calls: list[tuple] = []
        self.results: list[dict] = [{"title": "Film A", "rating": 8.0, "id": 1}]
        self.personal_results: list[dict] = []

    def get_recommendations(self, category, period, genres=None, page=1, is_turkish=False, filters=None) -> list:
        self.calls.append((category, period, genres, page, is_turkish, filters))
        return list(self.results)

    def search(self, category, query, page=1, show_adult=False) -> list:
        self.search_calls.append((category, query, page))
        self.search_adult_flags.append(show_adult)
        return [{"title": f"{query} sonucu", "rating": 7.0, "id": 100}]

    def get_personal(self, category, seeds) -> list:
        self.personal_calls.append((category, tuple(seeds)))
        return list(self.personal_results)


class FakeSettings:
    """QSettings yerine bellekte tutulur (testler gerçek kayıt defterine yazmaz)."""

    store: dict = {}

    def value(self, key, default=None, type=None):  # noqa: A002 - QSettings imzası
        return self.store.get(key, default)

    def setValue(self, key, value) -> None:  # noqa: N802
        self.store[key] = value


@pytest.fixture()
def bridge(monkeypatch: pytest.MonkeyPatch) -> tuple[db.DiscoverBridge, FakeApi]:
    _app()
    api = FakeApi()
    FakeSettings.store = {}
    monkeypatch.setattr(db, "QSettings", FakeSettings)
    monkeypatch.setattr(db, "ApiService", lambda: api)
    monkeypatch.setattr(db.DiscoverBridge, "_detect_missing_key", lambda self: "TMDB")
    model = db.DiscoverBridge()
    model._hidden_repo.clear()  # testler arası temiz başlangıç (ortak geçici DB)
    yield model, api
    model._hidden_repo.clear()


def test_same_filter_is_served_from_cache_and_refresh_bypasses_it(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    model.fetchRecommendations()
    wait_for(lambda: len(model.items) == 1)
    model.setCategory("Dizi")
    wait_for(lambda: bool(api.calls) and api.calls[-1][0] == "Dizi" and not model.isLoading)
    assert len(api.calls) == 2

    model.setCategory("Film")  # ilk filtreye dönüş: API'ye gidilmez
    wait_for(lambda: model.activeCategory == "Film" and not model.isLoading)
    assert len(api.calls) == 2 and model.items[0]["title"] == "Film A"

    model.refresh()  # Yenile: önbelleği atlar
    wait_for(lambda: len(api.calls) == 3)


def test_cache_entries_expire(bridge: tuple[db.DiscoverBridge, FakeApi], monkeypatch: pytest.MonkeyPatch) -> None:
    model, api = bridge
    model.fetchRecommendations()
    wait_for(lambda: len(api.calls) == 1 and not model.isLoading)
    for key, (stamp, results) in list(model._cache.items()):
        model._cache[key] = (stamp - db.CACHE_TTL_SEC - 1, results)  # süresi dolmuş
    model.fetchRecommendations()
    wait_for(lambda: len(api.calls) == 2)


def test_periods_follow_category_and_active_period_stays_valid(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, _ = bridge
    keys = lambda: [p["key"] for p in model.periods]  # noqa: E731
    assert "upcoming" in keys()
    model.setPeriod("upcoming")
    assert model.activePeriod == "upcoming"

    model.setCategory("Kitap")  # kitapta "upcoming" yok: etkin dönem ilk geçerli döneme düşer
    assert "upcoming" not in keys()
    assert model.activePeriod == keys()[0]
    assert any(p["name"] == "Mutlaka Okunmalı" for p in model.periods)

    model.setCategory("Oyun")
    assert any(p["name"] == "Mutlaka Oynanmalı" for p in model.periods)


def test_missing_key_is_reported_only_for_empty_results(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    api.results = []
    model.fetchRecommendations()
    wait_for(lambda: model.missingKey == "TMDB")

    api.results = [{"title": "Film B", "rating": 7.0, "id": 2}]
    model.refresh()
    wait_for(lambda: model.missingKey == "")


def test_has_activity_ignores_case_and_turkish_letters(monkeypatch: pytest.MonkeyPatch) -> None:
    from bridges.activity_bridge import ActivityBridge

    _app()
    activities = ActivityBridge()
    monkeypatch.setattr(activities._repo, "get_type_name_pairs", lambda: [("Film", "Işık Hızında İz"), ("Oyun", "Hades")])
    activities._added_keys = None
    assert activities.hasActivity("ışık hızında iz", "Film") is True
    assert activities.hasActivity("HADES", "Oyun") is True
    assert activities.hasActivity("Hades", "Film") is False  # tür farklı
    assert activities.hasActivity("Bilinmeyen", "Film") is False

    activities.loadActivities()  # liste yenilenince önbellek sıfırlanır
    assert activities._added_keys is None


def _settle(model: db.DiscoverBridge) -> None:
    wait_for(lambda: not model.isLoading)


def test_search_mode_uses_search_api_and_has_its_own_cache(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    model.fetchRecommendations()
    wait_for(lambda: len(model.items) == 1)

    model.setSearchQuery("  inception ")
    wait_for(lambda: bool(api.search_calls) and not model.isLoading)
    assert api.search_calls == [("Film", "inception", 1)] and model.searchQuery == "inception"
    assert model.items[0]["title"] == "inception sonucu"

    model.setSearchQuery("")  # aramayı kapatınca normal liste önbellekten gelir
    wait_for(lambda: model.items and model.items[0]["title"] == "Film A")
    assert len(api.calls) == 1


def test_empty_search_gives_a_specific_hint(bridge: tuple[db.DiscoverBridge, FakeApi], monkeypatch: pytest.MonkeyPatch) -> None:
    model, api = bridge
    monkeypatch.setattr(api, "search", lambda category, query, page=1, show_adult=False: [])
    model.setSearchQuery("zzzz")
    wait_for(lambda: model.emptyHint != "")
    assert "zzzz" in model.emptyHint


def test_hidden_items_are_filtered_and_can_be_restored(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    api.results = [{"title": "Film A", "rating": 8.0, "id": 1}, {"title": "Film B", "rating": 7.0, "id": 2}]
    notes: list[tuple] = []
    model.notification.connect(lambda *args: notes.append(args))
    model.fetchRecommendations()
    wait_for(lambda: len(model.items) == 2)

    model.hideItem("Film", 1, "Film A")
    assert [it["title"] for it in model.items] == ["Film B"] and model.hiddenCount == 1
    assert notes and notes[-1][0] == "info"

    model.setCategory("Dizi")  # gizleme kategoriye özeldir
    wait_for(lambda: len(model.items) == 2)
    model.setCategory("Film")
    wait_for(lambda: model.activeCategory == "Film" and not model.isLoading)
    assert [it["title"] for it in model.items] == ["Film B"]  # kalıcı: yeniden açılışta da gizli

    model.clearHidden()
    assert len(model.items) == 2 and model.hiddenCount == 0


def test_add_to_plans_creates_folder_once_and_rejects_duplicates(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, _ = bridge
    added: list[bool] = []
    notes: list[tuple] = []
    model.planAdded.connect(lambda: added.append(True))
    model.notification.connect(lambda *args: notes.append(args))
    title = "Plan Testi Filmi"

    assert model.addToPlans("Film", title) is True
    assert added == [True] and notes[-1][0] == "success"
    assert model.addToPlans("Film", title.upper()) is False  # büyük/küçük harf fark etmez
    assert notes[-1][0] == "warning"

    folders = [f for f in model._plan_repo.get_folders() if f.name == db.PLAN_FOLDER_NAME]
    assert len(folders) == 1
    plans = model._plan_repo.get_plans(folder_id=folders[0].id)
    plan = next(p for p in plans if p.title == f"Film: {title}")
    assert plan.scope == "yearly" and plan.status == "planned" and plan.month is None


def test_for_you_uses_seeds_and_excludes_owned_items(bridge: tuple[db.DiscoverBridge, FakeApi], monkeypatch: pytest.MonkeyPatch) -> None:
    model, api = bridge
    monkeypatch.setattr(model._activity_repo, "get_top_titles", lambda t, limit, min_rating: ["Sevdigim Film"])
    monkeypatch.setattr(model._activity_repo, "get_type_name_pairs", lambda: [("Film", "Sahip Olunan")])
    api.personal_results = [{"title": "Yeni Oneri", "rating": 8.0, "id": 5}, {"title": "SAHİP OLUNAN".replace("İ", "i"), "rating": 9.0, "id": 6}]

    model.setPeriod("for_you")
    wait_for(lambda: bool(model.items))
    assert api.personal_calls == [("Film", ("Sevdigim Film",))]
    assert [it["title"] for it in model.items] == ["Yeni Oneri"]
    assert model.hasMore is False  # tek sayfa

    monkeypatch.setattr(model._activity_repo, "get_top_titles", lambda t, limit, min_rating: [])
    model.refresh()
    wait_for(lambda: model.emptyHint != "")
    assert "puan" in model.emptyHint


def test_sort_and_min_rating_apply_to_loaded_items_without_new_requests(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    api.results = [
        {"title": "Bravo", "rating": 6.5, "id": 1, "date": "2020-01-01"},
        {"title": "Alfa", "rating": 9.0, "id": 2, "date": "2018-05-05"},
        {"title": "Charlie", "rating": 7.5, "id": 3, "date": "2024-03-03"},
    ]
    model.fetchRecommendations()
    wait_for(lambda: len(model.items) == 3)

    model.setSortMode("rating")
    assert [it["title"] for it in model.items] == ["Alfa", "Charlie", "Bravo"]
    model.setSortMode("year")
    assert [it["title"] for it in model.items] == ["Charlie", "Bravo", "Alfa"]
    model.setSortMode("title")
    assert [it["title"] for it in model.items] == ["Alfa", "Bravo", "Charlie"]

    model.setMinRating(7)
    assert [it["title"] for it in model.items] == ["Alfa", "Charlie"]
    model.setMinRating(0)
    assert len(model.items) == 3 and len(api.calls) == 1


def test_game_platform_filter_is_sent_and_cached_separately(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    model.setCategory("Oyun")
    wait_for(lambda: len(api.calls) == 1 and not model.isLoading)
    assert api.calls[-1][5]["platform"] is None

    model.setPlatform("PC")
    wait_for(lambda: len(api.calls) == 2 and not model.isLoading)
    assert api.calls[-1][5]["platform"] == 4

    model.setPlatform("Tümü")  # ilk filtreye dönüş önbellekten
    wait_for(lambda: model.platform == "Tümü" and not model.isLoading)
    assert len(api.calls) == 2

    model.setCategory("Film")  # platform yalnızca Oyun'da uygulanır
    wait_for(lambda: len(api.calls) == 3 and not model.isLoading)
    assert api.calls[-1][5]["platform"] is None


def test_multi_genre_selection_is_sent_as_api_values_and_cached_per_selection(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    assert "Tümü" not in model.availableGenres and "Aile" in model.availableGenres  # genişletilmiş liste

    model.setGenres(["Aksiyon", "Bilim Kurgu", "Yok Böyle Tür"])  # geçersiz ad yok sayılır
    wait_for(lambda: bool(api.calls) and not model.isLoading)
    assert model.activeGenres == ["Aksiyon", "Bilim Kurgu"]
    assert list(api.calls[-1][2]) == [28, 878] and api.calls[-1][5]["genre_mode"] == "all"

    model.setGenreMode("any")
    wait_for(lambda: len(api.calls) == 2 and not model.isLoading)
    assert api.calls[-1][5]["genre_mode"] == "any"

    model.setGenres([])  # seçimi temizleyince ilk (türsüz) liste
    wait_for(lambda: not model.isLoading)
    before = len(api.calls)
    model.setGenres(["Aksiyon", "Bilim Kurgu"])  # aynı seçim + mod ("any"): önbellekten, yeni istek yok
    wait_for(lambda: not model.isLoading)
    assert len(api.calls) == before


def test_category_change_resets_genres_and_anime(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    model.setGenres(["Aksiyon"])
    model.setAnime(True)
    wait_for(lambda: any(c[5]["anime"] is True for c in api.calls) and not model.isLoading)
    assert model.anime is True

    model.setCategory("Oyun")
    wait_for(lambda: model.activeCategory == "Oyun" and not model.isLoading)
    assert model.activeGenres == [] and model.anime is False
    model.setAnime(True)  # anime yalnızca Film/Dizi
    assert model.anime is False
    assert api.calls[-1][5]["anime"] is False


def test_decade_filter_applies_only_to_non_date_periods(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    assert model.yearFilterEnabled is False  # varsayılan dönem "Bu Ayın Trendleri" tarih bazlı
    model.setDecade("1990'lar")
    wait_for(lambda: not model.isLoading)
    assert api.calls == []  # tarih bazlı dönemde yıl seçmek istek atmaz

    model.setPeriod("all_time_best")
    wait_for(lambda: bool(api.calls) and not model.isLoading)
    assert model.yearFilterEnabled is True and api.calls[-1][5]["year_range"] == (1990, 1999)

    model.setSearchQuery("dune")  # arama sırasında yıl filtresi pasif
    assert model.yearFilterEnabled is False


def test_adult_content_is_hidden_by_default_and_toggle_is_persistent(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    api.results = [
        {"title": "Normal Film", "rating": 7.0, "id": 1},
        {"title": "Hentai Filmi", "rating": 6.0, "id": 2, "adult": True},
    ]
    assert model.showAdult is False
    model.setPeriod("all_time_best")
    wait_for(lambda: len(model.items) == 1)
    assert [it["title"] for it in model.items] == ["Normal Film"]
    assert api.calls[-1][5]["show_adult"] is False

    model.setShowAdult(True)
    wait_for(lambda: api.calls[-1][5]["show_adult"] is True and not model.isLoading)
    assert len(model.items) == 2
    assert FakeSettings.store["discover/showAdult"] is True  # kalıcı

    model.setShowAdult(False)
    wait_for(lambda: len(model.items) == 1)
    assert FakeSettings.store["discover/showAdult"] is False


def test_adult_toggle_state_is_read_from_settings_at_startup(monkeypatch: pytest.MonkeyPatch, bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    FakeSettings.store = {"discover/showAdult": True}
    assert db.DiscoverBridge().showAdult is True


def test_search_passes_adult_flag_to_the_api(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    model.setSearchQuery("ara")
    wait_for(lambda: bool(api.search_adult_flags) and not model.isLoading)
    assert api.search_adult_flags[-1] is False
    model.setShowAdult(True)
    wait_for(lambda: len(api.search_adult_flags) == 2 and not model.isLoading)
    assert api.search_adult_flags[-1] is True


def test_adult_search_terms_are_hidden_when_switch_is_off(bridge: tuple[db.DiscoverBridge, FakeApi]) -> None:
    model, api = bridge
    model.setSearchQuery("hentai")
    wait_for(lambda: model.emptyHint != "")
    assert model.items == [] and "+18" in model.emptyHint

    model.setShowAdult(True)  # anahtar açılınca aynı arama sonuç verir
    wait_for(lambda: len(model.items) == 1)
    assert model.emptyHint == "" or model.items
