# database/discover_cache.py
import json
import time
from typing import Any, Optional

from .connection import get_db
from logger_setup import logger


class DiscoverCache:
    """Keşfet detay, tohum eşleme ve vitrin sonuçları için kalıcı SQLite önbelleği."""

    def __init__(self):
        self.ensure_table_exists()
        self.purge_expired()

    def ensure_table_exists(self) -> None:
        sql = '''
            CREATE TABLE IF NOT EXISTS discover_cache (
                cache_key TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                expires_at REAL NOT NULL,
                created_at REAL NOT NULL
            )
        '''
        try:
            with get_db() as conn:
                conn.execute(sql)
        except Exception as e:
            logger.error(f"Hata (DiscoverCache.ensure_table_exists): {e}", exc_info=True)

    def get(self, key: str) -> Optional[Any]:
        now = time.time()
        try:
            with get_db() as conn:
                row = conn.execute(
                    "SELECT payload, expires_at FROM discover_cache WHERE cache_key = ?",
                    (key,),
                ).fetchone()
                if not row:
                    return None
                payload, expires_at = row[0], row[1]
                if expires_at <= now:
                    conn.execute("DELETE FROM discover_cache WHERE cache_key = ?", (key,))
                    return None
            return json.loads(payload)
        except Exception as e:
            logger.error(f"Hata (DiscoverCache.get): {e}", exc_info=True)
            return None

    def set(self, key: str, payload: Any, ttl_sec: int) -> bool:
        now = time.time()
        expires_at = now + max(1, int(ttl_sec))
        try:
            encoded = json.dumps(payload, ensure_ascii=False)
            with get_db() as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO discover_cache (cache_key, payload, expires_at, created_at) "
                    "VALUES (?, ?, ?, ?)",
                    (key, encoded, expires_at, now),
                )
            return True
        except Exception as e:
            logger.error(f"Hata (DiscoverCache.set): {e}", exc_info=True)
            return False

    def delete_prefix(self, prefix: str) -> bool:
        try:
            with get_db() as conn:
                conn.execute("DELETE FROM discover_cache WHERE cache_key LIKE ?", (f"{prefix}%",))
            return True
        except Exception as e:
            logger.error(f"Hata (DiscoverCache.delete_prefix): {e}", exc_info=True)
            return False

    def purge_expired(self) -> int:
        """Süresi dolmuş önbellek kayıtlarını toplu temizler ve silinen satır sayısını döndürür."""
        try:
            with get_db() as conn:
                cur = conn.execute("DELETE FROM discover_cache WHERE expires_at <= ?", (time.time(),))
                return cur.rowcount or 0
        except Exception as e:
            logger.error(f"Hata (DiscoverCache.purge_expired): {e}", exc_info=True)
            return 0

    def clear(self) -> bool:
        try:
            with get_db() as conn:
                conn.execute("DELETE FROM discover_cache")
            return True
        except Exception as e:
            logger.error(f"Hata (DiscoverCache.clear): {e}", exc_info=True)
            return False
