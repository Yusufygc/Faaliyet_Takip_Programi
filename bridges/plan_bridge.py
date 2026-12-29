# bridges/plan_bridge.py
from datetime import datetime
from PySide6.QtCore import (
    QObject, Signal, Slot, Property,
    QAbstractListModel, Qt, QModelIndex, QByteArray
)
from database.plan_repository import PlanRepository
from database.connection import get_db
from database.type_repository import TypeRepository
from bridges.activity_bridge import get_type_color
from models import Plan
from utils import date_prefix_range
from logger_setup import logger

MONTH_NAMES = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def get_priority_color(priority: str) -> str:
    p = (priority or "medium").lower()
    if p == "high":
        return "#D94B57"  # Sakin Kırmızı
    elif p == "medium":
        return "#D69E4E"  # Sıcak Amber
    elif p == "low":
        return "#34B383"  # Sakin Zümrüt
    return "#71788C"


def get_status_color(status: str) -> str:
    s = (status or "planned").lower()
    if s == "completed":
        return "#34B383"  # Sakin Zümrüt
    elif s == "in_progress":
        return "#6378E8"  # İndigo Mavi
    elif s == "archived":
        return "#71788C"  # Nötr Slate
    return "#D69E4E"      # Sıcak Amber (planned)


class PlanListModel(QAbstractListModel):
    """Hedefler ve Planlar için QML List/Grid modeli."""

    IdRole = Qt.UserRole + 1
    TitleRole = Qt.UserRole + 2
    DescriptionRole = Qt.UserRole + 3
    ScopeRole = Qt.UserRole + 4
    YearRole = Qt.UserRole + 5
    MonthRole = Qt.UserRole + 6
    StatusRole = Qt.UserRole + 7
    PriorityRole = Qt.UserRole + 9
    FolderIdRole = Qt.UserRole + 10
    FolderNameRole = Qt.UserRole + 11
    PeriodTextRole = Qt.UserRole + 12
    PriorityColorRole = Qt.UserRole + 13
    StatusColorRole = Qt.UserRole + 14

    def __init__(self, parent=None):
        super().__init__(parent)
        self._plans = []
        self._folder_map = {}

    def rowCount(self, parent=None) -> int:
        if parent is not None and parent.isValid():
            return 0
        return len(self._plans)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._plans)):
            return None

        p: Plan = self._plans[index.row()]

        if role == self.IdRole:
            return p.id
        elif role == self.TitleRole:
            return p.title or ""
        elif role == self.DescriptionRole:
            return p.description or ""
        elif role == self.ScopeRole:
            return p.scope or "monthly"
        elif role == self.YearRole:
            return p.year
        elif role == self.MonthRole:
            return p.month or 0
        elif role == self.StatusRole:
            return p.status or "planned"
        elif role == self.PriorityRole:
            return p.priority or "medium"
        elif role == self.FolderIdRole:
            return p.folder_id or 0
        elif role == self.FolderNameRole:
            return self._folder_map.get(p.folder_id, "Genel") if p.folder_id else "Genel"
        elif role == self.PeriodTextRole:
            if p.scope == "monthly" and p.month and 1 <= p.month <= 12:
                return f"{p.year} {MONTH_NAMES[p.month - 1]}"
            return f"{p.year} Yılı"
        elif role == self.PriorityColorRole:
            return get_priority_color(p.priority)
        elif role == self.StatusColorRole:
            return get_status_color(p.status)

        return None

    def roleNames(self) -> dict:
        return {
            self.IdRole: QByteArray(b"planId"),
            self.TitleRole: QByteArray(b"planTitle"),
            self.DescriptionRole: QByteArray(b"planDescription"),
            self.ScopeRole: QByteArray(b"planScope"),
            self.YearRole: QByteArray(b"planYear"),
            self.MonthRole: QByteArray(b"planMonth"),
            self.StatusRole: QByteArray(b"planStatus"),
            self.PriorityRole: QByteArray(b"planPriority"),
            self.FolderIdRole: QByteArray(b"planFolderId"),
            self.FolderNameRole: QByteArray(b"planFolderName"),
            self.PeriodTextRole: QByteArray(b"periodText"),
            self.PriorityColorRole: QByteArray(b"priorityColor"),
            self.StatusColorRole: QByteArray(b"statusColor"),
        }

    def set_data(self, plans: list, folder_map: dict):
        self.beginResetModel()
        self._plans = plans
        self._folder_map = folder_map
        self.endResetModel()


class PlanBridge(QObject):
    """Hedefler & Planlar Yönetim Köprüsü."""

    plansChanged = Signal()
    foldersChanged = Signal()
    yearlyGoalsChanged = Signal()
    planSaved = Signal(bool, str)
    folderSaved = Signal(bool, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._repo = PlanRepository()
        self._type_repo = TypeRepository()
        self._model = PlanListModel(self)

        self._active_folder_id = 0  # 0: Hepsi
        self._scope_filter = "all"   # all, yearly, monthly
        self._status_filter = "all"  # all, planned, in_progress, completed
        self._folders = []
        self._folder_map = {}

        self._total_count = 0
        self._completed_count = 0
        self._in_progress_count = 0

        self._goals_year = datetime.now().year
        self._yearly_goals = []

        self.loadFolders()
        self.loadPlans()
        self.loadYearlyGoals()

    # --- Property Tanımları ---

    @Property(QObject, constant=True)
    def model(self) -> PlanListModel:
        return self._model

    @Property(list, notify=foldersChanged)
    def folders(self) -> list:
        return self._folders

    @Property(int, notify=plansChanged)
    def activeFolderId(self) -> int:
        return self._active_folder_id

    @Property(int, notify=plansChanged)
    def totalPlansCount(self) -> int:
        return self._total_count

    @Property(int, notify=plansChanged)
    def completedPlansCount(self) -> int:
        return self._completed_count

    @Property(int, notify=plansChanged)
    def inProgressPlansCount(self) -> int:
        return self._in_progress_count

    @Property(list, notify=yearlyGoalsChanged)
    def yearlyGoals(self) -> list:
        return self._yearly_goals

    @Property(int, notify=yearlyGoalsChanged)
    def goalsYear(self) -> int:
        return self._goals_year

    # --- Slotlar: Veri Yükleme & Filtreleme ---

    @Slot()
    def loadFolders(self):
        """Klasörleri veritabanından çeker."""
        try:
            raw_folders = self._repo.get_folders()
            self._folder_map = {f.id: f.name for f in raw_folders}
            folder_list = [{"id": 0, "name": "Tümü"}]
            for f in raw_folders:
                folder_list.append({"id": f.id, "name": f.name})
            self._folders = folder_list
            self.foldersChanged.emit()
        except Exception as e:
            logger.error(f"PlanBridge loadFolders error: {e}", exc_info=True)

    @Slot()
    def loadPlans(self):
        """Planları filtreleyerek yükler."""
        try:
            raw_plans = self._repo.get_plans()

            self._total_count = len(raw_plans)
            self._completed_count = sum(1 for p in raw_plans if p.status == "completed")
            self._in_progress_count = sum(1 for p in raw_plans if p.status == "in_progress")

            filtered = []
            for p in raw_plans:
                # Klasör filtresi
                if self._active_folder_id > 0 and p.folder_id != self._active_folder_id:
                    continue

                # Kapsam filtresi
                if self._scope_filter != "all" and p.scope != self._scope_filter:
                    continue

                # Durum filtresi
                if self._status_filter != "all" and p.status != self._status_filter:
                    continue

                filtered.append(p)

            self._model.set_data(filtered, self._folder_map)
            self.plansChanged.emit()
        except Exception as e:
            logger.error(f"PlanBridge loadPlans error: {e}", exc_info=True)

    @Slot(int)
    def setActiveFolder(self, folder_id: int):
        if self._active_folder_id != folder_id:
            self._active_folder_id = folder_id
            self.loadPlans()

    @Slot(str)
    def setScopeFilter(self, scope: str):
        if self._scope_filter != scope:
            self._scope_filter = scope
            self.loadPlans()

    @Slot(str)
    def setStatusFilter(self, status: str):
        if self._status_filter != status:
            self._status_filter = status
            self.loadPlans()

    # --- Slotlar: Plan CRUD ---

    @Slot(str, str, str, int, int, str, int, result=bool)
    def addPlan(self, title: str, description: str, scope: str, year: int, month: int, priority: str, folder_id: int) -> bool:
        title = (title or "").strip()
        if not title:
            self.planSaved.emit(False, "Plan başlığı boş bırakılamaz.")
            return False

        fid = folder_id if folder_id and folder_id > 0 else None
        m = month if scope == "monthly" and month and month > 0 else None

        plan = Plan(
            id=None,
            title=title,
            description=(description or "").strip(),
            scope=scope or "monthly",
            year=year or datetime.now().year,
            month=m,
            status="planned",
            priority=priority or "medium",
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            folder_id=fid
        )

        success = self._repo.add_plan(plan)
        if success:
            self.planSaved.emit(True, f"'{title}' planı başarıyla eklendi.")
            self.loadPlans()
            return True
        else:
            self.planSaved.emit(False, "Plan eklenirken hata oluştu.")
            return False

    @Slot(int, str, str, str, str, int, result=bool)
    def updatePlan(self, plan_id: int, title: str, description: str, status: str, priority: str, folder_id: int) -> bool:
        title = (title or "").strip()
        if not title:
            self.planSaved.emit(False, "Plan başlığı boş bırakılamaz.")
            return False

        existing = self._repo.get_plan_by_id(plan_id)
        fid = folder_id if folder_id and folder_id > 0 else None

        plan = Plan(
            id=plan_id,
            title=title,
            description=(description or "").strip(),
            scope=existing.scope if existing else "monthly",
            year=existing.year if existing else datetime.now().year,
            month=existing.month if existing else None,
            status=status,
            priority=priority,
            created_at=existing.created_at if existing else "",
            folder_id=fid
        )

        success = self._repo.update_plan(plan)

        if success:
            self.planSaved.emit(True, f"'{title}' başarıyla güncellendi.")
            self.loadPlans()
            return True
        else:
            self.planSaved.emit(False, "Plan güncellenirken hata oluştu.")
            return False

    @Slot(int, str)
    def updateStatus(self, plan_id: int, status: str):
        plan = self._repo.get_plan_by_id(plan_id)
        if plan:
            self._repo.update_plan_status(plan_id, status)
            self.loadPlans()


    @Slot(int, result=bool)
    def deletePlan(self, plan_id: int) -> bool:
        success = self._repo.delete_plan(plan_id)
        if success:
            self.planSaved.emit(True, "Plan silindi.")
            self.loadPlans()
            return True
        return False

    @Slot(int, result=dict)
    def getPlanById(self, plan_id: int) -> dict:
        plan = self._repo.get_plan_by_id(plan_id)
        if not plan:
            return {}
        return {
            "id": plan.id,
            "title": plan.title,
            "description": plan.description or "",
            "scope": plan.scope,
            "year": plan.year,
            "month": plan.month or 1,
            "status": plan.status,
            "priority": plan.priority,
            "folderId": plan.folder_id or 0
        }

    # --- Slotlar: Klasör Yönetimi ---

    @Slot(str, result=bool)
    def addFolder(self, name: str) -> bool:
        name = (name or "").strip()
        if not name:
            self.folderSaved.emit(False, "Klasör adı boş olamaz.")
            return False
        success = self._repo.add_folder(name)
        if success:
            self.folderSaved.emit(True, f"'{name}' klasörü oluşturuldu.")
            self.loadFolders()
            self.loadPlans()
            return True
        self.folderSaved.emit(False, "Klasör oluşturulamadı.")
        return False

    @Slot(int, result=bool)
    def deleteFolder(self, folder_id: int) -> bool:
        success = self._repo.delete_folder(folder_id)
        if success:
            if self._active_folder_id == folder_id:
                self._active_folder_id = 0
            self.folderSaved.emit(True, "Klasör silindi.")
            self.loadFolders()
            self.loadPlans()
            return True
        return False

    # --- Slotlar: Canlı Yıllık Hedefler ---

    @Slot(int)
    def setGoalsYear(self, year: int):
        if year and year != self._goals_year:
            self._goals_year = int(year)
            self.loadYearlyGoals()

    @Slot()
    def loadYearlyGoals(self):
        """Yıllık hedefleri ve activities tablosundan canlı ilerleme sayılarını yükler."""
        try:
            goals = self._repo.get_yearly_goals(self._goals_year)
            bounds = date_prefix_range(str(self._goals_year))
            counts_by_type = {}
            total_year = 0
            if bounds:
                with get_db() as conn:
                    rows = conn.execute(
                        "SELECT type, COUNT(*) AS cnt FROM activities WHERE date >= ? AND date < ? GROUP BY type",
                        bounds,
                    ).fetchall()
                    for r in rows:
                        t_key = (r["type"] or "").strip().casefold()
                        cnt = int(r["cnt"])
                        counts_by_type[t_key] = counts_by_type.get(t_key, 0) + cnt
                        total_year += cnt

            enriched = []
            for g in goals:
                cat = g["category"]
                target = max(1, int(g["target_count"]))
                current = total_year if cat == "Tümü" else counts_by_type.get(cat.strip().casefold(), 0)
                pct = min(100, int(round((current / target) * 100)))
                color = "#5E6AD2" if cat == "Tümü" else get_type_color(cat)
                enriched.append({
                    "id": g["id"],
                    "year": g["year"],
                    "category": cat,
                    "current": current,
                    "target": target,
                    "percent": pct,
                    "color": color,
                    "reached": current >= target,
                })
            self._yearly_goals = enriched
            self.yearlyGoalsChanged.emit()
        except Exception as e:
            logger.error(f"PlanBridge loadYearlyGoals error: {e}", exc_info=True)

    @Slot(int, str, int, result=bool)
    def saveYearlyGoal(self, year: int, category: str, target_count: int) -> bool:
        cat = (category or "").strip() or "Tümü"
        yr = int(year or self._goals_year)
        tgt = int(target_count or 0)
        if tgt <= 0:
            self.planSaved.emit(False, "Hedef sayısı 0'dan büyük olmalıdır.")
            return False
        if self._repo.set_yearly_goal(yr, cat, tgt):
            self._goals_year = yr
            self.loadYearlyGoals()
            self.planSaved.emit(True, f"{yr} {cat} hedefi kaydedildi ({tgt}).")
            return True
        self.planSaved.emit(False, "Yıllık hedef kaydedilemedi.")
        return False

    @Slot(int, result=bool)
    def deleteYearlyGoal(self, goal_id: int) -> bool:
        if self._repo.delete_yearly_goal(goal_id):
            self.loadYearlyGoals()
            self.planSaved.emit(True, "Yıllık hedef silindi.")
            return True
        return False

    @Slot(int, result=dict)
    def parsePlanForActivity(self, plan_id: int) -> dict:
        """Liste öğesini Faaliyet Ekleme formuna aktarmak için tür ve başlığı ayırır."""
        plan = self._repo.get_plan_by_id(plan_id)
        if not plan:
            return {"category": "", "title": ""}

        title = (plan.title or "").strip()
        all_types = self._type_repo.get_all_types()
        type_map = {t.casefold(): t for t in all_types}

        # 1. "Kategori: Başlık" kalıbı (Keşfet'ten eklenenler vb.)
        if ":" in title:
            prefix, rest = title.split(":", 1)
            matched = type_map.get(prefix.strip().casefold())
            if matched and rest.strip():
                return {"category": matched, "title": rest.strip()}

        # 2. Klasör adından akıllı tür tahmini
        folder_name = self._folder_map.get(plan.folder_id, "").casefold() if plan.folder_id else ""
        folder_hints = [
            (("izleme", "film", "sinema"), "Film"),
            (("dizi", "sezon"), "Dizi"),
            (("okuma", "kitap", "roman"), "Kitap"),
            (("oyun", "game"), "Oyun"),
            (("kurs", "eğitim", "egitim", "kariyer", "gelişim"), "Kurs"),
            (("gezi", "şehir", "sehir", "seyahat"), "Şehir"),
        ]
        for keywords, fallback_cat in folder_hints:
            if any(k in folder_name for k in keywords) and fallback_cat.casefold() in type_map:
                return {"category": type_map[fallback_cat.casefold()], "title": title}

        return {"category": "", "title": title}
