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
        self.results: list[dict] = [{"title": "Film A", "rating": 8.0, "id": 1}]

    def get_recommendations(self, category, period, genre=None, page=1, is_turkish=False) -> list:
        self.calls.append((category, period, genre, page, is_turkish))
        return list(self.results)


@pytest.fixture()
def bridge(monkeypatch: pytest.MonkeyPatch) -> tuple[db.DiscoverBridge, FakeApi]:
    _app()
    api = FakeApi()
    monkeypatch.setattr(db, "ApiService", lambda: api)
    monkeypatch.setattr(db.DiscoverBridge, "_detect_missing_key", lambda self: "TMDB")
    return db.DiscoverBridge(), api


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
