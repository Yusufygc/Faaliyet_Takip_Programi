"""Çekirdek servis ve yardımcı modül testleri: _BaseApiService retry mantığı, PDFService, utils."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

from exceptions import ApiError, RateLimitError
from services import _base_api_service
from services.pdf_service import PDFService
import utils

pytestmark = pytest.mark.unit


@pytest.fixture
def fast_api_service(monkeypatch: pytest.MonkeyPatch) -> _base_api_service._BaseApiService:
    """Retry testlerinin uyku ve throttle beklemeden hızlı çalışmasını sağlar."""
    monkeypatch.setattr(_base_api_service, "_throttle", lambda url: None)
    monkeypatch.setattr(_base_api_service.time, "sleep", lambda _secs: None)
    return _base_api_service._BaseApiService()


def _fake_response(status_code: int, payload: dict | None = None, headers: dict | None = None):
    return SimpleNamespace(
        status_code=status_code,
        headers=headers or {},
        json=lambda: payload or {},
    )


def test_request_with_retry_success(fast_api_service, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def fake_get(url, params=None, headers=None, timeout=10):
        calls.append(url)
        return _fake_response(200, {"results": [1]})

    monkeypatch.setattr(_base_api_service._get_session(), "get", fake_get)
    resp = fast_api_service._request_with_retry("https://api.example.com/ok", {})
    assert resp.status_code == 200
    assert len(calls) == 1


def test_request_with_retry_4xx_fails_fast(fast_api_service, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def fake_get(url, params=None, headers=None, timeout=10):
        calls.append(url)
        return _fake_response(404)

    monkeypatch.setattr(_base_api_service._get_session(), "get", fake_get)
    with pytest.raises(ApiError) as exc_info:
        fast_api_service._request_with_retry("https://api.example.com/missing", {})
    assert exc_info.value.status_code == 404
    assert len(calls) == 1


def test_request_with_retry_5xx_retries_and_raises_api_error(fast_api_service, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def fake_get(url, params=None, headers=None, timeout=10):
        calls.append(url)
        return _fake_response(503)

    monkeypatch.setattr(_base_api_service._get_session(), "get", fake_get)
    with pytest.raises(ApiError) as exc_info:
        fast_api_service._request_with_retry("https://api.example.com/down", {})
    assert exc_info.value.status_code == 503
    assert len(calls) == _base_api_service._MAX_RETRIES


def test_request_with_retry_429_raises_rate_limit_error(fast_api_service, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def fake_get(url, params=None, headers=None, timeout=10):
        calls.append(url)
        return _fake_response(429, headers={"Retry-After": "0"})

    monkeypatch.setattr(_base_api_service._get_session(), "get", fake_get)
    with pytest.raises(RateLimitError) as exc_info:
        fast_api_service._request_with_retry("https://api.example.com/limited", {})
    assert exc_info.value.status_code == 429
    assert len(calls) == _base_api_service._MAX_RETRIES


def test_request_with_retry_timeout_and_connection_error(fast_api_service, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def fake_timeout(url, params=None, headers=None, timeout=10):
        calls.append("timeout")
        raise requests.Timeout("timed out")

    monkeypatch.setattr(_base_api_service._get_session(), "get", fake_timeout)
    with pytest.raises(ApiError, match="Timeout"):
        fast_api_service._request_with_retry("https://api.example.com/slow", {})
    assert len(calls) == _base_api_service._MAX_RETRIES

    def fake_generic_err(url, params=None, headers=None, timeout=10):
        raise requests.RequestException("generic failure")

    monkeypatch.setattr(_base_api_service._get_session(), "get", fake_generic_err)
    with pytest.raises(ApiError) as exc_info:
        fast_api_service._request_with_retry("https://api.example.com/err", {})
    assert isinstance(exc_info.value.__cause__, requests.RequestException)


def test_pdf_service_creates_turkish_and_empty_reports(tmp_path: Path) -> None:
    pdf = PDFService()
    out_file = tmp_path / "rapor.pdf"
    ok, msg = pdf.create_report(
        str(out_file),
        "Ağustos 2026 — Şehir & Öğrenme",
        {"Toplam": 2, "Ortalama Puan": "9.0"},
        [
            ("Film", "Güneşin İzi", "2026-08-01", "Güzel", 9, 1, "2026-08-02"),
            ("Kitap", "Çalıkuşu", "2026-08-10", "", 9, 2, None),
        ],
    )
    assert ok is True, msg
    assert out_file.is_file()
    raw = out_file.read_bytes()
    assert raw.startswith(b"%PDF-") and len(raw) > 500

    empty_file = tmp_path / "bos.pdf"
    ok_empty, _ = pdf.create_report(str(empty_file), "Boş Dönem", {"Toplam": 0}, [])
    assert ok_empty is True and empty_file.read_bytes().startswith(b"%PDF-")

    bad_path = tmp_path / "olmayan_klasor" / "hata.pdf"
    ok_bad, msg_bad = pdf.create_report(str(bad_path), "Hata", {}, [])
    assert ok_bad is False and "hata" in msg_bad.lower()


def test_utils_helpers() -> None:
    assert utils.norm_key("FİLM", "  İstanbul   Işığı ") == utils.norm_key("film", "istanbul ışığı")
    assert utils.is_valid_yyyymm("2026-08") is True
    assert utils.is_valid_yyyymm("2026-08-15") is True
    assert utils.is_valid_yyyymm("2026-13") is False
    assert utils.is_valid_yyyy("2026") is True
    assert utils.is_valid_yyyy("26") is False
    assert utils.is_valid_date("2026-08-15") is True
    assert utils.is_valid_date("15.08.2026") is True
    assert utils.is_valid_date("") is False
    assert utils.is_valid_date("gecersiz") is False
    assert utils.date_prefix_range("2026") == ("2026", "2027")
    assert utils.date_prefix_range("2026-05") == ("2026-05", "2026-06")
    assert utils.date_prefix_range("2026-12") == ("2026-12", "2027-01")
    assert utils.date_prefix_range("2026-12-31") == ("2026-12-31", "2027-01-01")
    assert utils.date_prefix_range("2026-13") is None
    assert utils.date_prefix_range("") is None
    assert Path(utils.get_resource_path("constants.py")).is_file()


def test_throttle_does_not_block_distinct_hosts(monkeypatch: pytest.MonkeyPatch) -> None:
    sleeps: list[float] = []
    clock = [100.0]
    monkeypatch.setattr(_base_api_service, "_last_request_times", {})
    monkeypatch.setattr(_base_api_service.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(_base_api_service.time, "sleep", lambda secs: sleeps.append(secs))

    _base_api_service._throttle("https://host-a.example.com/1")
    _base_api_service._throttle("https://host-b.example.com/1")
    assert sleeps == []

    # Aynı host için ikinci istek kilit dışında bekletilir
    _base_api_service._throttle("https://host-a.example.com/2")
    assert len(sleeps) == 1 and sleeps[0] > 0


def test_cover_fetch_service_lru_and_in_flight_dedup(monkeypatch: pytest.MonkeyPatch) -> None:
    from services import cover_fetch_service
    from services.cover_fetch_service import CoverFetchService

    monkeypatch.setattr(cover_fetch_service, "_MAX_CACHE_SIZE", 2)
    CoverFetchService._cache.clear()
    CoverFetchService._in_flight.clear()

    # LRU tahliyesi
    CoverFetchService._store_cache(("a", "Film"), "url-a")
    CoverFetchService._store_cache(("b", "Film"), "url-b")
    assert CoverFetchService.get_cached_cover("a", "Film") == "url-a"
    CoverFetchService._store_cache(("c", "Film"), "url-c")
    assert CoverFetchService.get_cached_cover("b", "Film") is None
    assert CoverFetchService.get_cached_cover("a", "Film") == "url-a"
    assert CoverFetchService.get_cached_cover("c", "Film") == "url-c"

    # In-flight deduplication: aynı kapak 2 kez paralel istendiğinde _search_cover 1 kez çalışır
    CoverFetchService._cache.clear()
    started = []
    results = []

    class _SyncPool:
        def start(self, worker):
            started.append(worker)

    monkeypatch.setattr(cover_fetch_service.QThreadPool, "globalInstance", staticmethod(lambda: _SyncPool()))
    monkeypatch.setattr(CoverFetchService, "_search_cover", classmethod(lambda cls, n, t: f"https://img/{n}"))

    CoverFetchService.get_cover_async("Dune", "Film", lambda u: results.append(("cb1", u)))
    CoverFetchService.get_cover_async("Dune", "Film", lambda u: results.append(("cb2", u)))
    assert len(started) == 1

    started[0].run()
    assert results == [("cb1", "https://img/Dune"), ("cb2", "https://img/Dune")]
    assert CoverFetchService.get_cached_cover("Dune", "Film") == "https://img/Dune"
    assert not CoverFetchService._in_flight

    CoverFetchService._cache.clear()
    CoverFetchService._in_flight.clear()
