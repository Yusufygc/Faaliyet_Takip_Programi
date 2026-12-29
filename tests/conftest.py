"""Test yalıtımı: testler gerçek kullanıcı verisine (veritabanı, günlük, güncelleme tercihleri, Windows kayıt defteri) dokunmaz; QML ekransız çalışır."""

from __future__ import annotations

import atexit
import os
from pathlib import Path
import shutil
import tempfile

# Ekransız QML çizimi
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# Veri klasörü modül içe aktarılırken (database.connection.DB_PATH) çözülür: bu yüzden burada, toplama aşamasında ayarlanır.
_TEST_HOME = Path(tempfile.mkdtemp(prefix="faaliyettakip_test_home_"))
os.environ["FAALIYETTAKIP_HOME"] = str(_TEST_HOME)
# Testler ağa güncelleme sorgusu atmaz
os.environ["FAALIYETTAKIP_NO_UPDATE_CHECK"] = "1"

# QSettings Windows kayıt defterine dokunmasın: geçici INI dosyasına yönlendirilir.
try:
    from PySide6.QtCore import QSettings

    _SETTINGS_DIR = _TEST_HOME / "settings"
    _SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(_SETTINGS_DIR))
except Exception:
    pass


def _cleanup_test_home() -> None:
    try:
        from diagnostics import shutdown_diagnostics

        shutdown_diagnostics()
    except Exception:
        pass
    try:
        from logger_setup import shutdown_logging

        shutdown_logging()
    except Exception:
        pass
    shutil.rmtree(_TEST_HOME, ignore_errors=True)


atexit.register(_cleanup_test_home)


def pytest_sessionfinish(session, exitstatus) -> None:
    _cleanup_test_home()
