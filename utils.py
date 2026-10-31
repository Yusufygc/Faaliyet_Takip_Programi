import sys
import os
from datetime import datetime

def get_resource_path(relative_path):
    """
    Uygulamanın kaynak dosyalarına (ikonlar, fontlar vb.) erişim sağlar.
    PyInstaller ve Nuitka (onefile) modlarında çalışır.
    """
    try:
        # PyInstaller temp folder
        base_path = sys._MEIPASS
    except Exception:
        # Nuitka onefile mode or Dev environment
        base_path = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base_path, relative_path)



HOME_ENV = "FAALIYETTAKIP_HOME"


def get_user_data_dir():
    """Kullanıcı verisi klasörü (veritabanı, günlük, güncelleme tercihleri); yoksa oluşturur.

    `FAALIYETTAKIP_HOME` ortam değişkeni varsa onu kullanır (testler ve derleme sonrası
    deneme gerçek kullanıcı verisine dokunmasın diye)."""
    from constants import DATA_DIR_NAME

    override = os.environ.get(HOME_ENV, "").strip()
    if override:
        data_dir = override
    elif sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        data_dir = os.path.join(base, DATA_DIR_NAME)
    else:
        data_dir = os.path.join(os.path.expanduser("~"), ".config", DATA_DIR_NAME)
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def norm_key(activity_type, name):
    """(tür, ad) çiftini karşılaştırma anahtarına çevirir: Türkçe I/İ doğru küçülür, büyük/küçük harf ve fazla boşluk yok sayılır."""

    def norm(text):
        return " ".join((text or "").replace("İ", "i").replace("I", "ı").casefold().split())

    return norm(activity_type), norm(name)


def is_valid_yyyymm(date_str):
    """YYYY-MM veya YYYY-MM-DD formatını doğrular."""
    for fmt in ("%Y-%m-%d", "%Y-%m"):
        try:
            datetime.strptime(date_str, fmt)
            return True
        except ValueError:
            continue
    return False

def is_valid_yyyy(date_str):
    """YYYY formatını doğrular."""
    try:
        datetime.strptime(date_str, "%Y")
        return True
    except ValueError:
        return False

def is_valid_date(date_str):
    """YYYY-MM-DD veya YYYY-MM formatındaki tarihleri doğrular."""
    if not date_str:
        return False
    for fmt in ("%Y-%m-%d", "%Y-%m", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            datetime.strptime(str(date_str).strip(), fmt)
            return True
        except ValueError:
            continue
    return False
