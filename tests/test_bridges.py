# tests/test_bridges.py
import sys
import os
import unittest

# Proje dizinini ekle
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from database.connection import init_db, get_db
from database.repository import ActivityRepository
from bridges.activity_bridge import ActivityBridge
from bridges.stats_bridge import StatsBridge
from bridges.plan_bridge import PlanBridge
from bridges.settings_bridge import SettingsBridge


class TestBridges(unittest.TestCase):
    def setUp(self):
        init_db()
        self.repo = ActivityRepository()
        self.repo.check_and_migrate_schema()
        self.created_activity_ids = []

    def tearDown(self):
        for aid in self.created_activity_ids:
            self.repo.delete(aid)

    def test_activity_bridge_crud_and_model(self):
        bridge = ActivityBridge()
        
        # 1. Faaliyet Ekle
        success = bridge.addActivity("Film", "Bridge Test Film", "2026-08-31", "Test Comment", 8.5, "2026-09-01")
        self.assertTrue(success)

        with get_db() as conn:
            aid = conn.execute("SELECT id FROM activities WHERE name='Bridge Test Film'").fetchone()[0]
            self.created_activity_ids.append(aid)

        # 2. Get By ID
        data = bridge.getActivityById(aid)
        self.assertEqual(data["name"], "Bridge Test Film")
        self.assertEqual(data["type"], "Film")
        self.assertEqual(data["rating"], 8.5)
        self.assertEqual(data["endDate"], "2026-09-01")

        # 3. Güncelle
        upd_success = bridge.updateActivity(aid, "Film", "Bridge Test Film Updated", "2026-08-31", "Updated Comment", 9.5)
        self.assertTrue(upd_success)
        upd_data = bridge.getActivityById(aid)
        self.assertEqual(upd_data["name"], "Bridge Test Film Updated")
        self.assertEqual(upd_data["rating"], 9.5)

        # 4. Otomatik Tamamlama
        suggestions = bridge.getNameSuggestions("Bridge")
        self.assertIn("Bridge Test Film Updated", suggestions)

        # 5. Silme
        del_success = bridge.deleteActivity(aid)
        self.assertTrue(del_success)
        self.assertIsNone(bridge.getActivityById(aid).get("id"))
        self.created_activity_ids.remove(aid)

    def test_stats_bridge(self):
        bridge = ActivityBridge()
        stats_bridge = StatsBridge()

        # Test verisi ekle
        bridge.addActivity("Kitap", "Stats Test Kitap", "2026-08-10", "", 7.0)
        with get_db() as conn:
            aid = conn.execute("SELECT id FROM activities WHERE name='Stats Test Kitap'").fetchone()[0]
            self.created_activity_ids.append(aid)

        stats_bridge.loadStats("2026-08", False, False)
        self.assertGreaterEqual(stats_bridge.kpiTotal, 1)
        self.assertGreater(len(stats_bridge.categoryDistribution), 0)

        # Trend analizi testi
        stats_bridge.loadTrend(2026, "Hepsi")
        self.assertGreaterEqual(stats_bridge.trendTotal, 1)
        self.assertEqual(len(stats_bridge.trendData), 12)

        month_details = stats_bridge.getMonthDetails("2026-08", "Hepsi")
        self.assertGreaterEqual(len(month_details), 1)

        # Sayfa boyutu testi
        bridge.setItemsPerPage(30)
        self.assertEqual(bridge.pageSize, 30)

        pdf_path = stats_bridge.getDefaultPdfPath("2026-08")
        self.assertTrue(pdf_path.endswith(".pdf"))

    def test_plan_bridge(self):
        plan_bridge = PlanBridge()
        
        # Klasör ekle
        f_success = plan_bridge.addFolder("Test Klasörü")
        self.assertTrue(f_success)
        
        folders = [f for f in plan_bridge.folders if f["name"] == "Test Klasörü"]
        self.assertTrue(len(folders) > 0)
        folder_id = folders[0]["id"]

        # Plan ekle
        p_success = plan_bridge.addPlan("Test Hedefi", "Açıklama", "monthly", 2026, 8, "high", folder_id)
        self.assertTrue(p_success)

        # Plan güncelle
        plans = plan_bridge._repo.get_plans(folder_id=folder_id)
        self.assertTrue(len(plans) > 0)
        plan_id = plans[0].id

        plan_bridge.updateStatus(plan_id, "completed")
        p_updated = plan_bridge.getPlanById(plan_id)
        self.assertEqual(p_updated["status"], "completed")

        # Temizle
        plan_bridge.deletePlan(plan_id)
        plan_bridge.deleteFolder(folder_id)

    def test_plan_bridge_yearly_goals_and_parse(self):
        act_bridge = ActivityBridge()
        plan_bridge = PlanBridge()

        act_bridge.addActivity("Kitap", "Hedef Test Kitabı", "2026-05-10", "", 9.0)
        with get_db() as conn:
            aid = conn.execute("SELECT id FROM activities WHERE name='Hedef Test Kitabı'").fetchone()[0]
            self.created_activity_ids.append(aid)

        self.assertTrue(plan_bridge.saveYearlyGoal(2026, "Kitap", 10))
        self.assertTrue(plan_bridge.saveYearlyGoal(2026, "Tümü", 20))
        plan_bridge.setGoalsYear(2026)
        plan_bridge.loadYearlyGoals()

        goals_by_cat = {g["category"]: g for g in plan_bridge.yearlyGoals}
        self.assertIn("Kitap", goals_by_cat)
        self.assertIn("Tümü", goals_by_cat)
        self.assertGreaterEqual(goals_by_cat["Kitap"]["current"], 1)
        self.assertEqual(goals_by_cat["Kitap"]["target"], 10)
        self.assertGreaterEqual(goals_by_cat["Tümü"]["current"], 1)

        # Upsert günceller, silme temizler
        self.assertTrue(plan_bridge.saveYearlyGoal(2026, "Kitap", 1))
        goals_by_cat = {g["category"]: g for g in plan_bridge.yearlyGoals}
        self.assertEqual(goals_by_cat["Kitap"]["target"], 1)
        self.assertTrue(goals_by_cat["Kitap"]["reached"])

        for g in list(plan_bridge.yearlyGoals):
            self.assertTrue(plan_bridge.deleteYearlyGoal(g["id"]))

        # Keşfet biçimli başlık ayrıştırma ("Film: Arrival")
        self.assertTrue(plan_bridge.addPlan("Film: Test Keşfet Filmi", "", "yearly", 2026, 0, "medium", 0))
        plans = [p for p in plan_bridge._repo.get_plans() if p.title == "Film: Test Keşfet Filmi"]
        self.assertTrue(plans)
        parsed = plan_bridge.parsePlanForActivity(plans[0].id)
        self.assertEqual(parsed["category"], "Film")
        self.assertEqual(parsed["title"], "Test Keşfet Filmi")
        plan_bridge.deletePlan(plans[0].id)

    def test_compare_bridge_enriched_metrics(self):
        from bridges.compare_bridge import CompareBridge

        act_bridge = ActivityBridge()
        cmp_bridge = CompareBridge()

        act_bridge.addActivity("Film", "Cmp Film A1", "2026-04-01", "", 8.0)
        act_bridge.addActivity("Film", "Cmp Film A2", "2026-04-05", "", 10.0)
        act_bridge.addActivity("Kitap", "Cmp Kitap B1", "2025-04-10", "", 7.0)
        with get_db() as conn:
            for nm in ("Cmp Film A1", "Cmp Film A2", "Cmp Kitap B1"):
                row = conn.execute("SELECT id FROM activities WHERE name=?", (nm,)).fetchone()
                if row:
                    self.created_activity_ids.append(row[0])

        cmp_bridge.compare("month", "2026-04", "month", "2025-04")
        self.assertEqual(cmp_bridge.totalA, 2)
        self.assertEqual(cmp_bridge.totalB, 1)
        self.assertEqual(cmp_bridge.avgRatingA, 9.0)
        self.assertEqual(cmp_bridge.avgRatingB, 7.0)
        self.assertEqual(cmp_bridge.topCategoryA, "Film")
        self.assertEqual(cmp_bridge.topCategoryCountA, 2)
        self.assertEqual(cmp_bridge.topCategoryB, "Kitap")
        self.assertEqual(cmp_bridge.maxCategoryCount, 2)
        row_map = {r["name"]: r for r in cmp_bridge.categoryRows}
        self.assertEqual(row_map["Film"]["delta"], 2)
        self.assertEqual(row_map["Kitap"]["delta"], -1)
        self.assertEqual(row_map["Film"]["itemsA"][0]["rating"], 10.0)

    def test_settings_bridge(self):
        settings_bridge = SettingsBridge()
        
        t_success = settings_bridge.addType("TestOzelKategori")
        self.assertTrue(t_success)
        self.assertIn("TestOzelKategori", settings_bridge.typesList)

        d_success = settings_bridge.deleteType("TestOzelKategori")
        self.assertTrue(d_success)
        self.assertNotIn("TestOzelKategori", settings_bridge.typesList)

    def test_app_bridge_title_is_simplified(self):
        from bridges.app_bridge import AppBridge

        app_bridge = AppBridge()
        self.assertEqual(app_bridge.appTitle, "Faaliyet Takip")
        self.assertEqual(app_bridge.appName, "FaaliyetTakip")


if __name__ == '__main__':
    unittest.main()
