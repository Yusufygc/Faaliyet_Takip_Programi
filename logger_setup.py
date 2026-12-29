# logger_setup.py
"""Uygulama genelinde kullanılan loglama altyapısı ve hassas veri maskeleme."""

from __future__ import annotations

import logging
import logging.handlers
import os
import re
import sys

DEBUG_ENV = "FAALIYETTAKIP_DEBUG"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(threadName)s | %(name)s:%(lineno)d | %(message)s"
_LOG_MAX_BYTES = 5 * 1024 * 1024  # 5 MB
_LOG_BACKUP_COUNT = 3
_TRUE_VALUES = {"1", "true", "yes", "on"}

_APP_MODULE_LOGGERS = ("bridges", "database", "services")

# Hassas veri maskeleme desenleri
_QUERY_SECRET_RE = re.compile(
    r"([?&](?:api_key|key|token|access_token|secret|password)=)([^&\s'\"]+)",
    re.IGNORECASE,
)
_AUTH_BEARER_RE = re.compile(
    r"(Authorization\s*:\s*Bearer\s+)([^\s,;'\"]+)",
    re.IGNORECASE,
)
_HEADER_SECRET_RE = re.compile(
    r"""((?<![?&])(?:x-api-key|api_key|api-key)\s*[:=]\s*)([^\s,;'"&]+)""",
    re.IGNORECASE,
)


def redact_text(text: str) -> str:
    """Metin içindeki API anahtarı, token ve parola değerlerini `***` ile maskeler."""
    if not text:
        return text
    masked = _QUERY_SECRET_RE.sub(r"\1***", text)
    masked = _AUTH_BEARER_RE.sub(r"\1***", masked)
    masked = _HEADER_SECRET_RE.sub(r"\1***", masked)
    return masked


class SensitiveDataFilter(logging.Filter):
    """Log kayıtlarından hassas anahtar ve token bilgilerini temizler."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
            masked = redact_text(message)
            if masked != message:
                record.msg = masked
                record.args = ()
            if record.exc_text:
                record.exc_text = redact_text(record.exc_text)
        except Exception:
            # Filtre hatası log kaydını tamamen yutmamalı
            pass
        return True


def _get_app_logger_names() -> tuple[str, ...]:
    from constants import APP_NAME

    return (APP_NAME, *_APP_MODULE_LOGGERS)


def is_debug_enabled() -> bool:
    """Ortam değişkeni veya `--debug` CLI bayrağıyla debug modunun açık olup olmadığını döndürür."""
    env_val = os.environ.get(DEBUG_ENV, "").strip().lower()
    if env_val in _TRUE_VALUES:
        return True
    return "--debug" in sys.argv


def get_log_file_path(log_dir: str | None = None) -> str:
    """Uygulama günlük dosyasının (`app.log`) tam yolunu döndürür."""
    from constants import LOG_FILENAME
    from utils import get_user_data_dir

    base_dir = log_dir if log_dir is not None else get_user_data_dir()
    os.makedirs(base_dir, exist_ok=True)
    return os.path.join(base_dir, LOG_FILENAME)


def _get_log_file_path() -> str:
    """Geriye dönük uyumluluk sarmalayıcısı."""
    return get_log_file_path()


def _clear_handlers(logger_names: tuple[str, ...]) -> None:
    """Belirtilen logger'lardan handler'ları tekil olarak çıkarır ve kapatır."""
    seen: list[logging.Handler] = []
    for name in logger_names:
        target = logging.getLogger(name)
        for handler in list(target.handlers):
            target.removeHandler(handler)
            if handler not in seen:
                seen.append(handler)
    for handler in seen:
        try:
            handler.flush()
        except Exception:
            pass
        try:
            handler.close()
        except Exception:
            pass


def setup_logger(debug: bool | None = None, log_dir: str | None = None) -> logging.Logger:
    """Logger yapılandırmasını idempotent biçimde oluşturur ve ana logger'ı döndürür."""
    from constants import APP_NAME

    logger_names = _get_app_logger_names()
    _clear_handlers(logger_names)

    effective_debug = is_debug_enabled() if debug is None else bool(debug)
    handler_level = logging.DEBUG if effective_debug else logging.INFO

    formatter = logging.Formatter(LOG_FORMAT)
    redactor = SensitiveDataFilter()

    handlers: list[logging.Handler] = []

    # Konsol Handler — --windowed EXE'de sys.stdout None olabilir
    if sys.stdout is not None:
        c_handler = logging.StreamHandler(sys.stdout)
        c_handler.setLevel(handler_level)
        c_handler.setFormatter(formatter)
        c_handler.addFilter(redactor)
        handlers.append(c_handler)

    # Dosya Handler — RotatingFileHandler: 5 MB × 3 backup
    try:
        f_handler = logging.handlers.RotatingFileHandler(
            get_log_file_path(log_dir),
            maxBytes=_LOG_MAX_BYTES,
            backupCount=_LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
        f_handler.setLevel(handler_level)
        f_handler.setFormatter(formatter)
        f_handler.addFilter(redactor)
        handlers.append(f_handler)
    except Exception as e:
        if sys.stderr is not None:
            print(f"[logger_setup] Dosya handler oluşturulamadı: {e}", file=sys.stderr)

    for name in logger_names:
        target = logging.getLogger(name)
        target.setLevel(logging.DEBUG)
        target.propagate = False
        for handler in handlers:
            target.addHandler(handler)

    return logging.getLogger(APP_NAME)


def set_debug_mode(enabled: bool) -> None:
    """Çalışma zamanında tüm uygulama handler'larının seviyesini DEBUG veya INFO yapar."""
    new_level = logging.DEBUG if enabled else logging.INFO
    seen: set[int] = set()
    for name in _get_app_logger_names():
        target = logging.getLogger(name)
        for handler in target.handlers:
            if id(handler) not in seen:
                handler.setLevel(new_level)
                seen.add(id(handler))


def get_logger(name: str | None = None) -> logging.Logger:
    """Belirtilen isimde veya ana uygulama adıyla logger döndürür."""
    from constants import APP_NAME

    return logging.getLogger(name if name else APP_NAME)


def shutdown_logging() -> None:
    """Uygulama kapanırken tüm handler'ları flush edip kapatır."""
    _clear_handlers(_get_app_logger_names())


# Global logger nesnesi
logger = setup_logger()
