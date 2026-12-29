# bridges/compare_bridge.py
from PySide6.QtCore import QObject, Signal, Slot, Property
from database.repository import ActivityRepository
from database.type_repository import TypeRepository
from bridges.activity_bridge import get_type_color
from logger_setup import logger


def _calc_avg_rating(items: list) -> float:
    ratings = [float(it["rating"]) for it in items if it.get("rating") is not None and float(it["rating"]) > 0]
    if not ratings:
        return 0.0
    return round(sum(ratings) / len(ratings), 1)


def _top_category(grouped: dict) -> tuple[str, int]:
    best_name = "-"
    best_count = 0
    for cat, items in grouped.items():
        if len(items) > best_count:
            best_name = cat
            best_count = len(items)
    return best_name, best_count


class CompareBridge(QObject):
    """İki dönemi (ay/yıl) tür bazında, puan ve delta metrikleriyle karşılaştırma köprüsü."""

    comparisonLoaded = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._repo = ActivityRepository()
        self._type_repo = TypeRepository()

        self._total_a = 0
        self._total_b = 0
        self._avg_rating_a = 0.0
        self._avg_rating_b = 0.0
        self._top_cat_a = "-"
        self._top_cat_count_a = 0
        self._top_cat_b = "-"
        self._top_cat_count_b = 0
        self._max_cat_count = 1
        self._columns = []
        self._items_a = []
        self._items_b = []
        self._category_rows = []

    # --- Property Tanımları ---

    @Property(int, notify=comparisonLoaded)
    def totalA(self) -> int:
        return self._total_a

    @Property(int, notify=comparisonLoaded)
    def totalB(self) -> int:
        return self._total_b

    @Property(float, notify=comparisonLoaded)
    def avgRatingA(self) -> float:
        return self._avg_rating_a

    @Property(float, notify=comparisonLoaded)
    def avgRatingB(self) -> float:
        return self._avg_rating_b

    @Property(str, notify=comparisonLoaded)
    def topCategoryA(self) -> str:
        return self._top_cat_a

    @Property(int, notify=comparisonLoaded)
    def topCategoryCountA(self) -> int:
        return self._top_cat_count_a

    @Property(str, notify=comparisonLoaded)
    def topCategoryB(self) -> str:
        return self._top_cat_b

    @Property(int, notify=comparisonLoaded)
    def topCategoryCountB(self) -> int:
        return self._top_cat_count_b

    @Property(int, notify=comparisonLoaded)
    def maxCategoryCount(self) -> int:
        return self._max_cat_count

    @Property(list, notify=comparisonLoaded)
    def columns(self) -> list:
        return self._columns

    @Property(list, notify=comparisonLoaded)
    def itemsA(self) -> list:
        return self._items_a

    @Property(list, notify=comparisonLoaded)
    def itemsB(self) -> list:
        return self._items_b

    @Property(list, notify=comparisonLoaded)
    def categoryRows(self) -> list:
        return self._category_rows

    # --- Slotlar ---

    @Slot(str, result=list)
    def getAvailablePeriods(self, period_type: str = "month") -> list:
        """Kullanılabilir dönemleri (YYYY-MM veya YYYY) döndürür."""
        return self._repo.get_available_periods(period_type)

    @Slot(str, str, str, str)
    def compare(self, scope_a: str, period_a: str, scope_b: str, period_b: str):
        """İki dönemi (her biri kendi ölçeğinde) tür bazında, puan ve delta metrikleriyle karşılaştırır."""
        try:
            raw_a = self._repo.get_comparison_detailed(period_a)
            raw_b = self._repo.get_comparison_detailed(period_b)

            def group_rows(rows):
                grouped = {}
                all_items = []
                for row in rows:
                    t = row[0]
                    name = row[1]
                    rating = float(row[2]) if row[2] is not None else 0.0
                    date_str = row[3] or ""
                    item = {"name": name, "rating": rating, "date": date_str}
                    grouped.setdefault(t, []).append(item)
                    all_items.append(item)
                return grouped, all_items

            grouped_a, all_items_a = group_rows(raw_a)
            grouped_b, all_items_b = group_rows(raw_b)

            all_types = list(self._type_repo.get_all_types())
            for extra in list(grouped_a.keys()) + list(grouped_b.keys()):
                if extra not in all_types:
                    all_types.append(extra)

            # Geriye dönük uyumlu kolon/liste yapısı
            self._columns = [{"name": t, "color": get_type_color(t)} for t in all_types]
            self._items_a = [[it["name"] for it in grouped_a.get(t, [])] for t in all_types]
            self._items_b = [[it["name"] for it in grouped_b.get(t, [])] for t in all_types]
            self._total_a = len(raw_a)
            self._total_b = len(raw_b)

            # Zenginleştirilmiş KPI metrikleri
            self._avg_rating_a = _calc_avg_rating(all_items_a)
            self._avg_rating_b = _calc_avg_rating(all_items_b)
            self._top_cat_a, self._top_cat_count_a = _top_category(grouped_a)
            self._top_cat_b, self._top_cat_count_b = _top_category(grouped_b)

            # Butterfly & Hizalı detay satırları (yalnız en az bir dönemde kaydı olan türler)
            cat_rows = []
            max_cnt = 1
            for t in all_types:
                ia = grouped_a.get(t, [])
                ib = grouped_b.get(t, [])
                if not ia and not ib:
                    continue
                ca = len(ia)
                cb = len(ib)
                max_cnt = max(max_cnt, ca, cb)
                cat_rows.append({
                    "name": t,
                    "color": get_type_color(t),
                    "countA": ca,
                    "countB": cb,
                    "delta": ca - cb,
                    "avgA": _calc_avg_rating(ia),
                    "avgB": _calc_avg_rating(ib),
                    "itemsA": ia,
                    "itemsB": ib,
                })

            cat_rows.sort(key=lambda r: (-max(r["countA"], r["countB"]), r["name"].casefold()))
            self._category_rows = cat_rows
            self._max_cat_count = max_cnt
        except Exception as e:
            logger.error(f"CompareBridge compare error: {e}", exc_info=True)
            self._columns = []
            self._items_a = []
            self._items_b = []
            self._category_rows = []
            self._total_a = 0
            self._total_b = 0
            self._avg_rating_a = 0.0
            self._avg_rating_b = 0.0
            self._top_cat_a = "-"
            self._top_cat_count_a = 0
            self._top_cat_b = "-"
            self._top_cat_count_b = 0
            self._max_cat_count = 1
        finally:
            self.comparisonLoaded.emit()
