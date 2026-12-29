# database/hidden_repository.py
from datetime import datetime

from .connection import get_db
from logger_setup import logger


class HiddenRepository:
    """Keşfet'te "İlgilenmiyorum" denen önerilerin kaydı (kategori + API kimliği)."""

    def __init__(self):
        self.ensure_table_exists()

    def ensure_table_exists(self):
        sql = '''
            CREATE TABLE IF NOT EXISTS hidden_discover (
                category TEXT NOT NULL,
                item_key TEXT NOT NULL,
                title TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (category, item_key)
            )
        '''
        try:
            with get_db() as conn:
                conn.execute(sql)
        except Exception as e:
            logger.error(f"Hata (HiddenRepository.ensure_table_exists): {e}", exc_info=True)

    def add(self, category: str, item_key: str, title: str = "") -> bool:
        sql = "INSERT OR REPLACE INTO hidden_discover (category, item_key, title, created_at) VALUES (?, ?, ?, ?)"
        try:
            with get_db() as conn:
                conn.execute(sql, (category, str(item_key), title, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            return True
        except Exception as e:
            logger.error(f"Hata (HiddenRepository.add): {e}", exc_info=True)
            return False

    def get_keys(self, category: str) -> set:
        try:
            with get_db() as conn:
                rows = conn.execute("SELECT item_key FROM hidden_discover WHERE category = ?", (category,)).fetchall()
            return {row[0] for row in rows}
        except Exception as e:
            logger.error(f"Hata (HiddenRepository.get_keys): {e}", exc_info=True)
            return set()

    def count(self) -> int:
        try:
            with get_db() as conn:
                return conn.execute("SELECT COUNT(*) FROM hidden_discover").fetchone()[0]
        except Exception as e:
            logger.error(f"Hata (HiddenRepository.count): {e}", exc_info=True)
            return 0

    def clear(self) -> bool:
        try:
            with get_db() as conn:
                conn.execute("DELETE FROM hidden_discover")
            return True
        except Exception as e:
            logger.error(f"Hata (HiddenRepository.clear): {e}", exc_info=True)
            return False
