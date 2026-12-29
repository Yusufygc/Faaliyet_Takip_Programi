# database/connection.py
import sqlite3
import os
from contextlib import contextmanager
from constants import DB_FILENAME
from exceptions import DatabaseError
from utils import get_user_data_dir
from logger_setup import logger

def get_db_path():
    """İşletim sistemine uyumlu veritabanı yolunu döndürür."""
    return os.path.join(get_user_data_dir(), DB_FILENAME)

DB_PATH = get_db_path()

def _configure_conn(conn: sqlite3.Connection) -> None:
    """Bağlantı bazlı foreign key ve performans pragmaları."""
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA synchronous=NORMAL;")


def init_db():
    """Veritabanını ve 'activities' tablosunu oluşturur (eğer yoksa)."""
    try:
        conn = sqlite3.connect(DB_PATH, timeout=15.0)
        # WAL modu veritabanı başlığında kalıcıdır; yalnız başlangıçta bir kez ayarlanır.
        conn.execute("PRAGMA journal_mode=WAL;")
        _configure_conn(conn)
        cursor = conn.cursor()

        cursor.execute('''
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            name TEXT NOT NULL,
            date TEXT NOT NULL,
            comment TEXT,
            rating INTEGER CHECK(rating IS NULL OR (rating >= 1 AND rating <= 10)),
            end_date TEXT
        )
        ''')
        conn.commit()
    except Exception as e:
        logger.critical("Veritabanı başlatılırken kritik hata: %s", e, exc_info=True)
        raise DatabaseError(f"Veritabanı başlatılamadı: {e}") from e
    finally:
        if 'conn' in locals() and conn:
            conn.close()


@contextmanager
def get_db():
    """Repository metodları için bağlantı context manager'ı.

    Kullanım:
        with get_db() as conn:
            conn.execute(sql, params)

    Başarıda commit, hata durumunda rollback yapar ve bağlantıyı kapatır.
    """
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    _configure_conn(conn)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()