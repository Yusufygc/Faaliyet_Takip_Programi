# diagnostics.py
"""Hata ayıklama, çökme kancaları, faulthandler ve Qt mesaj yönlendirme modülü."""

from __future__ import annotations

from datetime import datetime, timezone
import faulthandler
import logging
import os
from pathlib import Path
import platform
import sys
import threading
import traceback
from typing import Any, TextIO

from logger_setup import is_debug_enabled, logger, redact_text

CRASH_LOG_FILENAME = "crash_log.txt"
CRASH_LOG_MAX_BYTES = 2 * 1024 * 1024  # 2 MB

_orig_sys_excepthook = None
_orig_threading_excepthook = None
_hooks_installed = False
_faulthandler_file: TextIO | None = None
_orig_qt_handler = None
_qt_handler_installed = False


def get_crash_log_path(log_dir: str | None = None) -> Path:
    """Çökme günlüğü (`crash_log.txt`) dosya yolunu döndürür."""
    from utils import get_user_data_dir

    base_dir = Path(log_dir) if log_dir is not None else Path(get_user_data_dir())
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / CRASH_LOG_FILENAME


def collect_system_info() -> dict[str, str]:
    """Hassas veri içermeyen temel oturum ve ortam özetini toplar."""
    from constants import APP_NAME, VERSION
    from utils import get_user_data_dir

    try:
        import PySide6

        pyside_version = getattr(PySide6, "__version__", "unknown")
    except Exception:
        pyside_version = "N/A"

    return {
        "app": APP_NAME,
        "version": VERSION,
        "python": platform.python_version(),
        "pyside6": str(pyside_version),
        "platform": platform.platform(),
        "debug": str(is_debug_enabled()),
        "data_dir": get_user_data_dir(),
    }


def format_crash_report(
    exc_type: type[BaseException] | None,
    exc_value: BaseException | None,
    exc_tb: Any,
    *,
    context: str = "unhandled",
) -> str:
    """Zaman damgalı, ortam özetli ve maskelenmiş çökme raporu metni üretir."""
    timestamp = datetime.now(timezone.utc).isoformat()
    info = collect_system_info()
    tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb)) if exc_type else ""
    header = (
        f"=== CRASH REPORT ({context}) @ {timestamp} ===\n"
        f"app={info['app']} version={info['version']} python={info['python']} "
        f"pyside6={info['pyside6']} platform={info['platform']} debug={info['debug']}\n"
    )
    return redact_text(header + tb_text + "\n")


def write_crash_log(report: str, *, log_dir: str | None = None) -> Path | None:
    """Çökme raporunu boyut korumalı (2 MB rotasyon) `crash_log.txt` dosyasına yazar."""
    try:
        path = get_crash_log_path(log_dir)
        if path.exists() and path.stat().st_size >= CRASH_LOG_MAX_BYTES:
            backup = path.with_name(f"{CRASH_LOG_FILENAME}.1")
            os.replace(path, backup)
        sanitized = redact_text(report)
        if not sanitized.endswith("\n"):
            sanitized += "\n"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(sanitized)
        return path
    except Exception:
        return None


def install_exception_hooks(*, log_dir: str | None = None) -> None:
    """`sys.excepthook` ve `threading.excepthook` çökme yakalayıcılarını kurar."""
    global _orig_sys_excepthook, _orig_threading_excepthook, _hooks_installed

    if _hooks_installed:
        return

    _orig_sys_excepthook = sys.excepthook
    _orig_threading_excepthook = threading.excepthook

    def _sys_hook(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            if _orig_sys_excepthook is not None:
                _orig_sys_excepthook(exc_type, exc_value, exc_tb)
            return
        report = format_crash_report(exc_type, exc_value, exc_tb, context="sys.excepthook")
        logger.critical("Yakalanmayan istisna: %s", exc_value, exc_info=(exc_type, exc_value, exc_tb))
        write_crash_log(report, log_dir=log_dir)
        if _orig_sys_excepthook is not None:
            _orig_sys_excepthook(exc_type, exc_value, exc_tb)

    def _thread_hook(args: threading.ExceptHookArgs):
        if args.exc_type is not None and issubclass(args.exc_type, SystemExit):
            return
        thread_name = args.thread.name if args.thread is not None else "unknown"
        report = format_crash_report(
            args.exc_type,
            args.exc_value,
            args.exc_traceback,
            context=f"threading.excepthook[{thread_name}]",
        )
        logger.critical(
            "Arka plan thread hatası (%s): %s",
            thread_name,
            args.exc_value,
            exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
        )
        write_crash_log(report, log_dir=log_dir)
        if _orig_threading_excepthook is not None:
            _orig_threading_excepthook(args)

    sys.excepthook = _sys_hook
    threading.excepthook = _thread_hook
    _hooks_installed = True


def uninstall_exception_hooks() -> None:
    """Önceki `sys.excepthook` ve `threading.excepthook` işleyicilerini geri yükler."""
    global _orig_sys_excepthook, _orig_threading_excepthook, _hooks_installed

    if not _hooks_installed:
        return
    if _orig_sys_excepthook is not None:
        sys.excepthook = _orig_sys_excepthook
    if _orig_threading_excepthook is not None:
        threading.excepthook = _orig_threading_excepthook
    _orig_sys_excepthook = None
    _orig_threading_excepthook = None
    _hooks_installed = False


def install_faulthandler(*, log_dir: str | None = None) -> bool:
    """Native Qt/C++ çökmelerini `crash_log.txt` dosyasına yazması için `faulthandler`'ı açar."""
    global _faulthandler_file

    if _faulthandler_file is not None:
        return True
    try:
        path = get_crash_log_path(log_dir)
        _faulthandler_file = path.open("a", encoding="utf-8")
        faulthandler.enable(file=_faulthandler_file, all_threads=True)
        return True
    except Exception as exc:
        logger.warning("faulthandler etkinleştirilemedi: %s", exc)
        if _faulthandler_file is not None:
            try:
                _faulthandler_file.close()
            except Exception:
                pass
            _faulthandler_file = None
        return False


def uninstall_faulthandler() -> None:
    """`faulthandler`'ı devre dışı bırakır ve dosya tutamacını kapatır."""
    global _faulthandler_file

    if _faulthandler_file is None:
        return
    try:
        faulthandler.disable()
    except Exception:
        pass
    try:
        _faulthandler_file.flush()
    except Exception:
        pass
    try:
        _faulthandler_file.close()
    except Exception:
        pass
    _faulthandler_file = None


def install_qt_message_handler() -> None:
    """Qt/QML mesajlarını uygulama logger'ına (`<APP_NAME>.qt`) yönlendirir."""
    global _orig_qt_handler, _qt_handler_installed

    if _qt_handler_installed:
        return
    try:
        from PySide6.QtCore import QtMsgType, qInstallMessageHandler
        from constants import APP_NAME
    except Exception:
        return

    qt_logger = logging.getLogger(f"{APP_NAME}.qt")
    level_map = {
        QtMsgType.QtDebugMsg: logging.DEBUG,
        QtMsgType.QtInfoMsg: logging.INFO,
        QtMsgType.QtWarningMsg: logging.WARNING,
        QtMsgType.QtCriticalMsg: logging.ERROR,
        QtMsgType.QtFatalMsg: logging.CRITICAL,
    }

    def _qt_handler(msg_type, context, message):
        level = level_map.get(msg_type, logging.INFO)
        location = ""
        if context is not None and getattr(context, "file", None):
            location = f" ({context.file}:{getattr(context, 'line', 0)})"
        qt_logger.log(level, "%s%s", message, location)

    _orig_qt_handler = qInstallMessageHandler(_qt_handler)
    _qt_handler_installed = True


def uninstall_qt_message_handler() -> None:
    """Önceki Qt mesaj işleyicisini geri yükler."""
    global _orig_qt_handler, _qt_handler_installed

    if not _qt_handler_installed:
        return
    try:
        from PySide6.QtCore import qInstallMessageHandler

        qInstallMessageHandler(_orig_qt_handler)
    except Exception:
        pass
    _orig_qt_handler = None
    _qt_handler_installed = False


def log_startup_banner() -> None:
    """Açılışta tek satırlık sistem ve oturum özetini loglar."""
    info = collect_system_info()
    logger.info(
        "Oturum başladı | %s v%s | Python %s | PySide6 %s | %s | debug=%s",
        info["app"],
        info["version"],
        info["python"],
        info["pyside6"],
        info["platform"],
        info["debug"],
    )


def install_diagnostics(
    *,
    log_dir: str | None = None,
    enable_faulthandler: bool = True,
    enable_qt_handler: bool = True,
) -> None:
    """Tüm tanı ve çökme yakalama kancalarını tek adımda kurar."""
    install_exception_hooks(log_dir=log_dir)
    if enable_faulthandler:
        install_faulthandler(log_dir=log_dir)
    if enable_qt_handler:
        install_qt_message_handler()
    log_startup_banner()


def shutdown_diagnostics() -> None:
    """Kurulu tüm tanı ve çökme kancalarını güvenli biçimde kaldırır."""
    uninstall_qt_message_handler()
    uninstall_faulthandler()
    uninstall_exception_hooks()
