# database/repository.py
from .connection import get_db
from models import Activity, ActivityFilter
from utils import date_prefix_range, is_valid_yyyymm, is_valid_yyyy
from logger_setup import logger
from typing import Optional, Tuple, List


class ActivityRepository:
    """Faaliyet kayıtları için CRUD ve istatistik sorguları."""
    # __init__ kaldırıldı: init_db() ve check_and_migrate_schema() artık
    # uygulama yaşam döngüsünde bir kez çalıştırılmak üzere main.py'ye taşındı.

    def check_and_migrate_schema(self):
        """Veritabanı şemasını kontrol eder ve eksik kolonları ekler."""
        try:
            with get_db() as conn:
                cursor = conn.cursor()

                cursor.execute("PRAGMA table_info(activities)")
                columns = [row[1] for row in cursor.fetchall()]

                if "end_date" not in columns:
                    logger.info("Şema güncelleniyor: 'end_date' kolonu ekleniyor...")
                    cursor.execute("ALTER TABLE activities ADD COLUMN end_date TEXT")

                cursor.execute("PRAGMA index_list(activities)")
                indexes = [row[1] for row in cursor.fetchall()]

                if "idx_activities_date" not in indexes:
                    cursor.execute("CREATE INDEX idx_activities_date ON activities(date)")
                    logger.info("İndeks oluşturuldu: idx_activities_date")

                if "idx_activities_type" not in indexes:
                    cursor.execute("CREATE INDEX idx_activities_type ON activities(type)")
                    logger.info("İndeks oluşturuldu: idx_activities_type")

                if "idx_activities_type_lower" not in indexes:
                    cursor.execute("CREATE INDEX IF NOT EXISTS idx_activities_type_lower ON activities(lower(type))")
                    logger.info("İndeks oluşturuldu: idx_activities_type_lower")

                cursor.execute("PRAGMA table_info(plans)")
                plan_columns = [row[1] for row in cursor.fetchall()]

                if plan_columns and "folder_id" not in plan_columns:
                    logger.info("Şema güncelleniyor: plans tablosuna 'folder_id' kolonu ekleniyor...")
                    cursor.execute("ALTER TABLE plans ADD COLUMN folder_id INTEGER REFERENCES folders(id) ON DELETE SET NULL")

                cursor.execute("UPDATE activities SET date = date || '-01' WHERE length(date) = 7")
                normalized = cursor.rowcount
                if normalized > 0:
                    logger.info(f"Tarih formati normalize edildi: {normalized} kayit YYYY-MM -> YYYY-MM-01")

        except Exception as e:
            logger.error(f"Hata (ActivityRepository.check_and_migrate_schema): {e}", exc_info=True)

    def add(self, activity: Activity) -> bool:
        """Yeni bir faaliyeti veritabanına ekler."""
        sql = '''
            INSERT INTO activities (type, name, date, comment, rating, end_date)
            VALUES (?, ?, ?, ?, ?, ?)
        '''
        try:
            with get_db() as conn:
                conn.execute(sql, (
                    activity.type, activity.name, activity.date,
                    activity.comment, activity.rating, activity.end_date
                ))
            logger.info(f"Yeni faaliyet eklendi: {activity.name} ({activity.type})")
            return True
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.add): {e}", exc_info=True)
            return False

    def update(self, activity: Activity) -> bool:
        """Mevcut bir faaliyeti ID'sine göre günceller."""
        sql = '''
            UPDATE activities
            SET type = ?, name = ?, date = ?, comment = ?, rating = ?, end_date = ?
            WHERE id = ?
        '''
        try:
            with get_db() as conn:
                conn.execute(sql, (
                    activity.type, activity.name, activity.date,
                    activity.comment, activity.rating, activity.end_date,
                    activity.id
                ))
            logger.info(f"Faaliyet güncellendi: ID {activity.id} - {activity.name}")
            return True
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.update): {e}", exc_info=True)
            return False

    def delete(self, activity_id: int) -> bool:
        """Bir faaliyeti ID'sine göre siler."""
        try:
            with get_db() as conn:
                conn.execute("DELETE FROM activities WHERE id = ?", (activity_id,))
            logger.info(f"Faaliyet silindi: ID {activity_id}")
            return True
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.delete): {e}", exc_info=True)
            return False

    def get_by_id(self, activity_id: int) -> Optional[Activity]:
        """ID'ye göre tek bir faaliyet kaydını döndürür."""
        sql = "SELECT id, type, name, date, comment, rating, end_date FROM activities WHERE id = ?"
        try:
            with get_db() as conn:
                row = conn.execute(sql, (activity_id,)).fetchone()
            return Activity.from_row(row) if row else None
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_by_id): {e}", exc_info=True)
            return None

    def get_all_filtered(self, filter_obj: ActivityFilter) -> Tuple[List[Activity], int]:
        """Filtrelenmiş ve sayfalanmış faaliyet listesini döndürür."""
        base_query_parts = ["FROM activities WHERE 1=1"]
        params = []

        if filter_obj.type_filter != "Hepsi":
            base_query_parts.append("AND lower(type) = lower(?)")
            params.append(filter_obj.type_filter)

        if filter_obj.search_term:
            base_query_parts.append("AND lower(name) LIKE lower(?)")
            params.append(f"%{filter_obj.search_term}%")

        if filter_obj.date_filter:
            date_f = filter_obj.date_filter
            start_date, end_date = None, None

            if is_valid_yyyymm(date_f):
                start_date = f"{date_f}"
                end_date = f"{date_f}-31"
            elif is_valid_yyyy(date_f):
                start_date = f"{date_f}"
                end_date = f"{date_f}-12-31"

            if start_date and end_date:
                base_query_parts.append("AND date <= ? AND COALESCE(end_date, date) >= ?")
                params.append(end_date)
                params.append(start_date)

        base_query = " ".join(base_query_parts)

        try:
            with get_db() as conn:
                total_count = conn.execute(f"SELECT COUNT(*) {base_query}", params).fetchone()[0]

                offset = (filter_obj.page - 1) * filter_obj.items_per_page
                data_query = (
                    f"SELECT id, type, name, date, comment, rating, end_date {base_query} "
                    f"ORDER BY date DESC, id DESC LIMIT ? OFFSET ?"
                )
                rows = conn.execute(data_query, params + [filter_obj.items_per_page, offset]).fetchall()

            return [Activity.from_row(row) for row in rows], total_count

        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_all_filtered): {e}", exc_info=True)
            return [], 0

    def get_unique_names(self) -> list:
        """Otomatik tamamlama için benzersiz faaliyet isimlerini getirir."""
        sql = "SELECT DISTINCT name FROM activities ORDER BY name"
        try:
            with get_db() as conn:
                return [row[0] for row in conn.execute(sql).fetchall()]
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_unique_names): {e}", exc_info=True)
            return []

    def get_name_suggestions(self, prefix: str = "", limit: int = 10) -> list:
        """Otomatik tamamlama için eşleşen en fazla `limit` benzersiz faaliyet adını SQL tarafında döndürür."""
        clean = (prefix or "").strip()
        try:
            with get_db() as conn:
                if clean:
                    rows = conn.execute(
                        "SELECT DISTINCT name FROM activities WHERE lower(name) LIKE lower(?) ORDER BY name ASC LIMIT ?",
                        (f"%{clean}%", limit),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT DISTINCT name FROM activities ORDER BY name ASC LIMIT ?",
                        (limit,),
                    ).fetchall()
                return [row[0] for row in rows]
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_name_suggestions): {e}", exc_info=True)
            return []

    def get_top_titles(self, activity_type: str, limit: int = 3, min_rating: int = 8) -> list:
        """Türdeki en yüksek puanlı faaliyet adları ("Sana özel" önerilerin tohumu)."""
        sql = (
            "SELECT name FROM activities WHERE type = ? AND rating >= ? "
            "ORDER BY rating DESC, date DESC LIMIT ?"
        )
        try:
            with get_db() as conn:
                return [row[0] for row in conn.execute(sql, (activity_type, min_rating, limit)).fetchall()]
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_top_titles): {e}", exc_info=True)
            return []

    def get_rated_activities(self, activity_type: str, limit: int = 50) -> list:
        """Türdeki puanlı faaliyetleri (name, rating, date) olarak döndürür."""
        sql = (
            "SELECT name, rating, date FROM activities "
            "WHERE lower(type) = lower(?) AND rating > 0 "
            "ORDER BY rating DESC, date DESC LIMIT ?"
        )
        try:
            with get_db() as conn:
                return [(row[0], row[1], row[2]) for row in conn.execute(sql, (activity_type, limit)).fetchall()]
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_rated_activities): {e}", exc_info=True)
            return []

    def get_type_name_pairs(self) -> list:
        """(tür, isim) çiftlerini getirir (Keşfet'te "zaten ekli" işaretlemesi için)."""
        try:
            with get_db() as conn:
                return [(row[0], row[1]) for row in conn.execute("SELECT type, name FROM activities").fetchall()]
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_type_name_pairs): {e}", exc_info=True)
            return []

    # --- İstatistik, Karşılaştırma ve Rapor Sorguları ---

    def get_stats_by_type(self, date_prefix: str = "", year_only: bool = False, ignore_dates: bool = False) -> list:
        """StatsPage için gruplanmış istatistikleri çeker. Dönüş: (type, count, average_rating)"""
        query = "SELECT type, COUNT(*), AVG(CASE WHEN rating > 0 THEN rating END) FROM activities"
        params = []

        if not ignore_dates:
            if year_only and (not date_prefix or not is_valid_yyyy(date_prefix)):
                return []
            if not year_only and (not date_prefix or not is_valid_yyyymm(date_prefix)):
                return []
            bounds = date_prefix_range(date_prefix)
            if not bounds:
                return []
            query += " WHERE date >= ? AND date < ?"
            params.extend(bounds)

        query += " GROUP BY type ORDER BY COUNT(*) DESC"

        try:
            with get_db() as conn:
                return conn.execute(query, params).fetchall()
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_stats_by_type): {e}", exc_info=True)
            return []

    def get_monthly_category_distribution(self, year: int) -> list:
        """Yığılmış alan grafiği için ay + tür kırılımlı aktivite sayıları. Dönüş: [(ay, tür, sayı), ...]"""
        bounds = date_prefix_range(str(year))
        if not bounds:
            return []
        query = """
            SELECT CAST(substr(date, 6, 2) AS INTEGER) as month, type, COUNT(*)
            FROM activities
            WHERE date >= ? AND date < ?
            GROUP BY month, type
            ORDER BY month
        """
        try:
            with get_db() as conn:
                return conn.execute(query, bounds).fetchall()
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_monthly_category_distribution): {e}", exc_info=True)
            return []

    def get_details_for_type(self, activity_type: str, date_prefix: str = "", year_only: bool = False, ignore_dates: bool = False) -> list:
        """StatsPage detayları için (isim, tarih) listesini çeker."""
        query = "SELECT name, date FROM activities WHERE lower(type) = ?"
        params = [activity_type.lower()]

        if not ignore_dates:
            if year_only and (not date_prefix or not is_valid_yyyy(date_prefix)):
                return []
            if not year_only and (not date_prefix or not is_valid_yyyymm(date_prefix)):
                return []
            bounds = date_prefix_range(date_prefix)
            if not bounds:
                return []
            query += " AND date >= ? AND date < ?"
            params.extend(bounds)

        query += " ORDER BY date DESC"

        try:
            with get_db() as conn:
                return conn.execute(query, params).fetchall()
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_details_for_type): {e}", exc_info=True)
            return []

    def get_comparison_data(self, date_prefix: str) -> list:
        """ComparePage için (tür, isim) listesini çeker."""
        bounds = date_prefix_range(date_prefix)
        if not bounds:
            return []
        try:
            with get_db() as conn:
                return conn.execute(
                    "SELECT type, name FROM activities WHERE date >= ? AND date < ?",
                    bounds,
                ).fetchall()
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_comparison_data): {e}", exc_info=True)
            return []

    def get_comparison_detailed(self, date_prefix: str) -> list:
        """CompareView için (tür, isim, puan, tarih) listesini çeker."""
        bounds = date_prefix_range(date_prefix)
        if not bounds:
            return []
        try:
            with get_db() as conn:
                return conn.execute(
                    "SELECT type, name, rating, date FROM activities WHERE date >= ? AND date < ? "
                    "ORDER BY COALESCE(rating, 0) DESC, name ASC",
                    bounds,
                ).fetchall()
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_comparison_detailed): {e}", exc_info=True)
            return []

    def get_available_periods(self, period_type: str = "month") -> list:
        """ComparePage için mevcut dönemleri (YYYY-MM veya YYYY) çeker."""
        # substr burada SELECT projeksiyon içindir (WHERE filtresi değil) — indeks sorunu yok
        if period_type == "month":
            query = "SELECT DISTINCT substr(date, 1, 7) as period FROM activities ORDER BY period DESC"
        else:
            query = "SELECT DISTINCT substr(date, 1, 4) as period FROM activities ORDER BY period DESC"

        try:
            with get_db() as conn:
                return [row[0] for row in conn.execute(query).fetchall()]
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_available_periods): {e}", exc_info=True)
            return []

    def get_detailed_data_for_pdf(self, date_prefix: str) -> list:
        """PDF Raporu için tüm detaylı veriyi çeker."""
        params: tuple = ()
        if date_prefix:
            bounds = date_prefix_range(date_prefix)
            if not bounds:
                return []
            query = (
                "SELECT type, name, date, comment, rating, id, end_date FROM activities "
                "WHERE date >= ? AND date < ? ORDER BY date, type, name"
            )
            params = bounds
        else:
            query = "SELECT type, name, date, comment, rating, id, end_date FROM activities ORDER BY date, type, name"
        try:
            with get_db() as conn:
                return conn.execute(query, params).fetchall()
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_detailed_data_for_pdf): {e}", exc_info=True)
            return []

    def get_monthly_activity_counts(self, year: int, category: str = None) -> list:
        """Trend Analizi için aylık aktivite sayılarını çeker. Dönüş: [(ay_numarası, sayi), ...]"""
        bounds = date_prefix_range(str(year))
        if not bounds:
            return []
        query = """
            SELECT CAST(substr(date, 6, 2) AS INTEGER) as month, COUNT(*)
            FROM activities
            WHERE date >= ? AND date < ?
        """
        params = list(bounds)

        if category and category != "Hepsi":
            query += " AND type = ?"
            params.append(category)

        query += " GROUP BY month ORDER BY month"

        try:
            with get_db() as conn:
                return conn.execute(query, params).fetchall()
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_monthly_activity_counts): {e}", exc_info=True)
            return []

    def get_activity_details_by_month(self, date_str: str, category: str = None) -> list:
        """Belirli bir aydaki aktivitelerin detaylarını getirir. Dönüş: [(name, date), ...]"""
        bounds = date_prefix_range(date_str)
        if not bounds:
            return []
        query = "SELECT name, date FROM activities WHERE date >= ? AND date < ?"
        params = list(bounds)

        if category and category != "Hepsi":
            query += " AND type = ?"
            params.append(category)

        query += " ORDER BY date DESC, name ASC"

        try:
            with get_db() as conn:
                return conn.execute(query, params).fetchall()
        except Exception as e:
            logger.error(f"Hata (ActivityRepository.get_activity_details_by_month): {e}", exc_info=True)
            return []

