"""Loglama, hassas veri maskeleme, çökme kancaları, Qt mesaj yönlendirme ve istisna hiyerarşisi testleri."""

from __future__ import annotations

import logging
from pathlib import Path
import sys
import threading

import pytest

from constants import APP_NAME, LOG_FILENAME
import diagnostics
from exceptions import (
    ApiError,
    AppError,
    ConfigurationError,
    DatabaseError,
    PDFExportError,
    RateLimitError,
    ValidationError,
)
import logger_setup
from services.update_service import InstallerBlockedError, UpdateError


pytestmark = pytest.mark.unit


@pytest.fixture
def isolated_logger(tmp_path: Path):
    """Test sırasında izole log klasörü kullanır ve ardından varsayılan yapılandırmayı geri yükler."""
    try:
        yield tmp_path
    finally:
        logger_setup.setup_logger()


def test_exception_hierarchy_and_user_message() -> None:
    err = AppError("teknik detay", user_message="Kullanıcı dostu mesaj")
    assert str(err) == "teknik detay"
    assert err.user_message == "Kullanıcı dostu mesaj"

    api_err = ApiError("HTTP 500", status_code=500)
    assert isinstance(api_err, AppError)
    assert api_err.status_code == 500
    assert api_err.user_message == "HTTP 500"

    rate_err = RateLimitError("https://api.example.com")
    assert isinstance(rate_err, ApiError)
    assert rate_err.status_code == 429
    assert rate_err.url == "https://api.example.com"

    for cls in (DatabaseError, ValidationError, ConfigurationError, PDFExportError, UpdateError, InstallerBlockedError):
        assert issubclass(cls, AppError)


def test_redact_text_masks_sensitive_values() -> None:
    raw = (
        "GET https://api.themoviedb.org/3/search/movie?api_key=SECRET123&query=dune&token=TOK999 "
        "Authorization: Bearer BEARERXYZ x-api-key: HDRKEY777"
    )
    masked = logger_setup.redact_text(raw)
    assert "SECRET123" not in masked
    assert "TOK999" not in masked
    assert "BEARERXYZ" not in masked
    assert "HDRKEY777" not in masked
    assert "api_key=***" in masked
    assert "token=***" in masked
    assert "Authorization: Bearer ***" in masked
    assert "query=dune" in masked


def test_sensitive_data_filter_masks_formatted_log_records(isolated_logger: Path) -> None:
    log = logger_setup.setup_logger(debug=True, log_dir=str(isolated_logger))
    log.info("İstek: https://api.rawg.io/api/games?key=%s&page=%d", "RAWG_TOP_SECRET", 2)
    logger_setup.shutdown_logging()

    content = (isolated_logger / LOG_FILENAME).read_text(encoding="utf-8")
    assert "RAWG_TOP_SECRET" not in content
    assert "key=***&page=2" in content


def test_setup_logger_is_idempotent_and_switches_debug_mode(
    isolated_logger: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = logger_setup.setup_logger(debug=False, log_dir=str(isolated_logger))
    initial_count = len(log.handlers)
    log = logger_setup.setup_logger(debug=False, log_dir=str(isolated_logger))
    assert len(log.handlers) == initial_count

    log.debug("gizli debug mesajı")
    logger_setup.set_debug_mode(True)
    log.debug("görünür debug mesajı")
    logger_setup.shutdown_logging()

    content = (isolated_logger / LOG_FILENAME).read_text(encoding="utf-8")
    assert "gizli debug mesajı" not in content
    assert "görünür debug mesajı" in content

    monkeypatch.setenv(logger_setup.DEBUG_ENV, "1")
    assert logger_setup.is_debug_enabled() is True


def test_module_loggers_route_to_app_log(isolated_logger: Path) -> None:
    logger_setup.setup_logger(debug=False, log_dir=str(isolated_logger))
    logging.getLogger("services.update_service").warning("update_service uyarı testi")
    logging.getLogger("bridges.update_bridge").warning("update_bridge uyarı testi")
    logger_setup.shutdown_logging()

    content = (isolated_logger / LOG_FILENAME).read_text(encoding="utf-8")
    assert "update_service uyarı testi" in content
    assert "update_bridge uyarı testi" in content


def test_format_crash_report_and_rotation(tmp_path: Path) -> None:
    crash_path = tmp_path / diagnostics.CRASH_LOG_FILENAME
    crash_path.write_text("x" * diagnostics.CRASH_LOG_MAX_BYTES, encoding="utf-8")

    try:
        raise RuntimeError("boom?api_key=LEAKME")
    except RuntimeError:
        report = diagnostics.format_crash_report(*sys.exc_info(), context="unit_test")

    assert "CRASH REPORT (unit_test)" in report
    assert "LEAKME" not in report
    assert "api_key=***" in report

    written = diagnostics.write_crash_log(report, log_dir=str(tmp_path))
    assert written == crash_path
    backup = tmp_path / f"{diagnostics.CRASH_LOG_FILENAME}.1"
    assert backup.is_file()
    assert "CRASH REPORT (unit_test)" in crash_path.read_text(encoding="utf-8")


def test_exception_hooks_log_sys_and_thread_exceptions(
    isolated_logger: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    logger_setup.setup_logger(debug=False, log_dir=str(isolated_logger))
    seen_sys: list[str] = []
    seen_thread: list[str] = []
    fake_sys = lambda et, ev, tb: seen_sys.append(str(ev))  # noqa: E731
    fake_thread = lambda args: seen_thread.append(str(args.exc_value))  # noqa: E731
    monkeypatch.setattr(sys, "excepthook", fake_sys)
    monkeypatch.setattr(threading, "excepthook", fake_thread)
    try:
        diagnostics.install_exception_hooks(log_dir=str(isolated_logger))

        # Doğrudan sys.excepthook tetikleme
        try:
            raise ValueError("sys hook test hatası")
        except ValueError:
            sys.excepthook(*sys.exc_info())

        # Arka plan thread yakalanmayan hata testi
        def _boom():
            raise RuntimeError("thread hook test hatası")

        worker = threading.Thread(target=_boom, name="TestCrashWorker")
        worker.start()
        worker.join(timeout=5)
    finally:
        diagnostics.uninstall_exception_hooks()

    assert sys.excepthook is fake_sys
    assert threading.excepthook is fake_thread
    assert seen_sys == ["sys hook test hatası"]
    assert seen_thread == ["thread hook test hatası"]

    crash_text = (isolated_logger / diagnostics.CRASH_LOG_FILENAME).read_text(encoding="utf-8")
    assert "sys hook test hatası" in crash_text
    assert "thread hook test hatası" in crash_text
    assert "TestCrashWorker" in crash_text


def test_qt_message_handler_routes_warning(caplog: pytest.LogCaptureFixture) -> None:
    from PySide6.QtCore import qWarning

    qt_logger_name = f"{APP_NAME}.qt"
    target = logging.getLogger(qt_logger_name)
    prev_propagate = target.propagate
    target.propagate = True
    try:
        diagnostics.install_qt_message_handler()
        with caplog.at_level(logging.WARNING, logger=qt_logger_name):
            qWarning("qt_handler_probe_warning")
    finally:
        diagnostics.uninstall_qt_message_handler()
        target.propagate = prev_propagate

    assert any("qt_handler_probe_warning" in rec.getMessage() for rec in caplog.records)
