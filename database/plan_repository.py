# database/plan_repository.py
from .connection import get_db
from models import Plan, Folder
from logger_setup import logger


class PlanRepository:
    """Plan, hedef ve klasör işlemleri için veritabanı sınıfı."""

    def __init__(self):
        self.ensure_folders_table_exists()
        self.ensure_plans_table_exists()
        self.ensure_yearly_goals_table_exists()

    # --- Klasör (Folder) İşlemleri ---

    def ensure_folders_table_exists(self):
        """Folders tablosunu oluşturur."""
        sql = '''
            CREATE TABLE IF NOT EXISTS folders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        '''
        try:
            with get_db() as conn:
                conn.execute(sql)
        except Exception as e:
            logger.error(f"Hata (PlanRepository.ensure_folders_table_exists): {e}", exc_info=True)

    def get_folders(self) -> list:
        """Tüm klasörleri getirir."""
        sql = "SELECT id, name, created_at FROM folders ORDER BY name"
        try:
            with get_db() as conn:
                return [Folder.from_row(row) for row in conn.execute(sql).fetchall()]
        except Exception as e:
            logger.error(f"Hata (PlanRepository.get_folders): {e}", exc_info=True)
            return []

    def add_folder(self, name: str) -> bool:
        """Yeni klasör ekler."""
        try:
            with get_db() as conn:
                conn.execute("INSERT INTO folders (name) VALUES (?)", (name,))
            return True
        except Exception as e:
            logger.error(f"Hata (PlanRepository.add_folder): {e}", exc_info=True)
            return False

    def delete_folder(self, folder_id: int) -> bool:
        """Klasörü siler. İçindeki planların folder_id'si NULL olur (ON DELETE SET NULL)."""
        try:
            with get_db() as conn:
                conn.execute("DELETE FROM folders WHERE id=?", (folder_id,))
            return True
        except Exception as e:
            logger.error(f"Hata (PlanRepository.delete_folder): {e}", exc_info=True)
            return False

    # --- Plan / Hedef İşlemleri ---

    def ensure_plans_table_exists(self):
        """Plans tablosunu oluşturur."""
        sql = '''
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                scope TEXT NOT NULL,
                year INTEGER NOT NULL,
                month INTEGER,
                status TEXT DEFAULT 'planned',
                priority TEXT DEFAULT 'medium',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                folder_id INTEGER REFERENCES folders(id) ON DELETE SET NULL
            )
        '''
        try:
            with get_db() as conn:
                conn.execute(sql)
        except Exception as e:
            logger.error(f"Hata (PlanRepository.ensure_plans_table_exists): {e}", exc_info=True)

    def add_plan(self, plan: Plan) -> bool:
        """Yeni plan ekler."""
        sql = '''
            INSERT INTO plans (title, description, scope, year, month, status, priority, created_at, folder_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''
        try:
            with get_db() as conn:
                conn.execute(sql, (
                    plan.title, plan.description, plan.scope, plan.year, plan.month,
                    plan.status, plan.priority, plan.created_at, plan.folder_id
                ))
            return True
        except Exception as e:
            logger.error(f"Hata (PlanRepository.add_plan): {e}", exc_info=True)
            return False

    def update_plan(self, plan: Plan) -> bool:
        """Planı günceller."""
        sql = '''
            UPDATE plans
            SET title=?, description=?, status=?, priority=?, folder_id=?
            WHERE id=?
        '''
        try:
            with get_db() as conn:
                conn.execute(sql, (
                    plan.title, plan.description, plan.status,
                    plan.priority, plan.folder_id, plan.id
                ))
            return True
        except Exception as e:
            logger.error(f"Hata (PlanRepository.update_plan): {e}", exc_info=True)
            return False

    def update_plan_status(self, plan_id: int, status: str) -> bool:
        """Sadece durumu günceller."""
        try:
            with get_db() as conn:
                conn.execute("UPDATE plans SET status=? WHERE id=?", (status, plan_id))
            return True
        except Exception as e:
            logger.error(f"Hata (PlanRepository.update_plan_status): {e}", exc_info=True)
            return False

    def delete_plan(self, plan_id: int) -> bool:
        """Planı siler."""
        try:
            with get_db() as conn:
                conn.execute("DELETE FROM plans WHERE id=?", (plan_id,))
            return True
        except Exception as e:
            logger.error(f"Hata (PlanRepository.delete_plan): {e}", exc_info=True)
            return False

    def get_plan_by_id(self, plan_id: int):
        """ID'ye göre tek bir plan döndürür."""
        sql = "SELECT id, title, description, scope, year, month, status, priority, created_at, folder_id FROM plans WHERE id = ?"
        try:
            with get_db() as conn:
                row = conn.execute(sql, (plan_id,)).fetchone()
            return Plan.from_row(row) if row else None
        except Exception as e:
            logger.error(f"Hata (PlanRepository.get_plan_by_id): {e}", exc_info=True)
            return None

    def get_plans(self, scope: str = None, year: int = None, month: int = None, folder_id: int = None) -> list:
        """Filtreye göre planları getirir. Parametreler verilmezse tüm planları getirir."""
        query = "SELECT id, title, description, scope, year, month, status, priority, created_at, folder_id FROM plans WHERE 1=1"
        params = []

        if scope and scope != "all":
            query += " AND scope=?"
            params.append(scope)

        if year:
            query += " AND year=?"
            params.append(year)

        if month is not None and month > 0:
            query += " AND month=?"
            params.append(month)

        if folder_id is not None and folder_id > 0:
            query += " AND folder_id=?"
            params.append(folder_id)

        query += " ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, id DESC"

        try:
            with get_db() as conn:
                return [Plan.from_row(row) for row in conn.execute(query, params).fetchall()]
        except Exception as e:
            logger.error(f"Hata (PlanRepository.get_plans): {e}", exc_info=True)
            return []

    # --- Yıllık Sayısal Hedef (Yearly Goals) İşlemleri ---

    def ensure_yearly_goals_table_exists(self):
        """Faaliyetlerden canlı beslenen yıllık hedefler tablosunu oluşturur."""
        sql = '''
            CREATE TABLE IF NOT EXISTS yearly_goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                category TEXT NOT NULL,
                target_count INTEGER NOT NULL CHECK(target_count > 0),
                UNIQUE(year, category)
            )
        '''
        try:
            with get_db() as conn:
                conn.execute(sql)
        except Exception as e:
            logger.error(f"Hata (PlanRepository.ensure_yearly_goals_table_exists): {e}", exc_info=True)

    def get_yearly_goals(self, year: int) -> list:
        """Belirtilen yıla ait yıllık hedefleri getirir."""
        sql = """
            SELECT id, year, category, target_count
            FROM yearly_goals
            WHERE year = ?
            ORDER BY CASE WHEN category = 'Tümü' THEN 0 ELSE 1 END, category ASC
        """
        try:
            with get_db() as conn:
                rows = conn.execute(sql, (year,)).fetchall()
                return [
                    {
                        "id": r["id"],
                        "year": r["year"],
                        "category": r["category"],
                        "target_count": r["target_count"],
                    }
                    for r in rows
                ]
        except Exception as e:
            logger.error(f"Hata (PlanRepository.get_yearly_goals): {e}", exc_info=True)
            return []

    def set_yearly_goal(self, year: int, category: str, target_count: int) -> bool:
        """Yıllık hedef ekler veya günceller (aynı yıl + kategori için upsert)."""
        sql = """
            INSERT INTO yearly_goals (year, category, target_count)
            VALUES (?, ?, ?)
            ON CONFLICT(year, category) DO UPDATE SET target_count = excluded.target_count
        """
        try:
            with get_db() as conn:
                conn.execute(sql, (year, category, target_count))
            return True
        except Exception as e:
            logger.error(f"Hata (PlanRepository.set_yearly_goal): {e}", exc_info=True)
            return False

    def delete_yearly_goal(self, goal_id: int) -> bool:
        """Yıllık hedefi siler."""
        try:
            with get_db() as conn:
                conn.execute("DELETE FROM yearly_goals WHERE id = ?", (goal_id,))
            return True
        except Exception as e:
            logger.error(f"Hata (PlanRepository.delete_yearly_goal): {e}", exc_info=True)
            return False

