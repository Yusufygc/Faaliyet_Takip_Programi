"""Test yalıtımı: testler gerçek kullanıcı verisine (veritabanı, günlük, güncelleme tercihleri) dokunmaz; QML ekransız çalışır."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile

# Ekransız QML çizimi
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# Veri klasörü modül içe aktarılırken (database.connection.DB_PATH) çözülür: bu yüzden burada, toplama aşamasında ayarlanır.
_TEST_HOME = Path(tempfile.mkdtemp(prefix="faaliyettakip_test_home_"))
os.environ["FAALIYETTAKIP_HOME"] = str(_TEST_HOME)
# Testler ağa güncelleme sorgusu atmaz
os.environ["FAALIYETTAKIP_NO_UPDATE_CHECK"] = "1"
