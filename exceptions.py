# exceptions.py
"""Uygulama genelinde kullanılan özel istisna hiyerarşisi."""


class AppError(Exception):
    """Tüm uygulama hatalarının temel sınıfı."""

    def __init__(self, message: str = "", *, user_message: str | None = None):
        super().__init__(message)
        self.user_message = user_message or message


class DatabaseError(AppError):
    """Veritabanı işlemlerinde oluşan hatalar."""


class ApiError(AppError):
    """Harici API çağrılarında oluşan hatalar."""

    def __init__(self, message: str, status_code: int | None = None, *, user_message: str | None = None):
        super().__init__(message, user_message=user_message)
        self.status_code = status_code


class RateLimitError(ApiError):
    """API rate limit aşımı (HTTP 429)."""

    def __init__(self, url: str = ""):
        super().__init__(f"Rate limit aşıldı: {url}", status_code=429)
        self.url = url


class ValidationError(AppError):
    """Kullanıcı girdisi veya iş kuralı doğrulama hataları."""


class ConfigurationError(AppError):
    """Eksik API anahtarı, keyring veya ayar yapılandırma hataları."""


class PDFExportError(AppError):
    """PDF rapor üretim hataları."""
