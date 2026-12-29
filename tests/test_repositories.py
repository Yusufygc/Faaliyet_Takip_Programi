"""Veritabanı bağlantı ve repository katmanı için izole entegrasyon testleri."""

from __future__ import annotations

from pathlib import Path
import sqlite3
import time

import pytest

from database import connection
from database.discover_cache import DiscoverCache
from database.hidden_repository import HiddenRepository
from database.plan_repository import PlanRepository
from database.repository import ActivityRepository
from database.type_repository import TypeRepository
from exceptions import DatabaseError
from models import Activity, ActivityFilter, Plan

pytestmark = pytest.mark.integration


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_repo.db"
    monkeypatch.setattr(connection, "DB_PATH", str(db_file))
    connection.init_db()
    return db_file


def test_init_db_raises_database_error_on_invalid_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Var olan bir klasörü DB dosyası gibi göstermek sqlite3.OperationalError üretir.
    monkeypatch.setattr(connection, "DB_PATH", str(tmp_path))
    with pytest.raises(DatabaseError):
        connection.init_db()


def test_activity_repository_crud_and_filtering(isolated_db: Path) -> None:
    repo = ActivityRepository()
    repo.check_and_migrate_schema()

    assert repo.add(Activity(id=None, type="Film", name="Interstellar", date="2026-01-10", comment="Harika", rating=10))
    assert repo.add(Activity(id=None, type="Kitap", name="Dune", date="2026-02-05", comment="Klasik", rating=9))
    assert repo.add(Activity(id=None, type="Film", name="Arrival", date="2026-02-20", comment="Derin", rating=9))

    items, total = repo.get_all_filtered(ActivityFilter(type_filter="Film", page=1, items_per_page=10))
    assert total == 2
    assert [a.name for a in items] == ["Arrival", "Interstellar"]

    items_search, total_search = repo.get_all_filtered(ActivityFilter(search_term="dune", page=1, items_per_page=10))
    assert total_search == 1
    assert items_search[0].type == "Kitap"

    items_date, total_date = repo.get_all_filtered(ActivityFilter(date_filter="2026-02", page=1, items_per_page=10))
    assert total_date == 2

    target = items[0]
    fetched = repo.get_by_id(target.id)
    assert fetched is not None and fetched.name == "Arrival"

    fetched.comment = "Güncellenmiş yorum"
    assert repo.update(fetched)
    assert repo.get_by_id(target.id).comment == "Güncellenmiş yorum"

    assert repo.delete(target.id)
    assert repo.get_by_id(target.id) is None


def test_check_and_migrate_schema_adds_end_date_and_normalizes_dates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    legacy_db = tmp_path / "legacy.db"
    conn = sqlite3.connect(legacy_db)
    conn.execute(
        "CREATE TABLE activities (id INTEGER PRIMARY KEY AUTOINCREMENT, type TEXT, name TEXT, date TEXT, comment TEXT, rating INTEGER)"
    )
    conn.execute("INSERT INTO activities (type, name, date, comment, rating) VALUES ('Film', 'Eski Film', '2025-07', '', 8)")
    conn.commit()
    conn.close()

    monkeypatch.setattr(connection, "DB_PATH", str(legacy_db))
    repo = ActivityRepository()
    repo.check_and_migrate_schema()

    with connection.get_db() as db:
        cols = [row[1] for row in db.execute("PRAGMA table_info(activities)").fetchall()]
        date_val = db.execute("SELECT date FROM activities WHERE name='Eski Film'").fetchone()[0]
        indexes = [row[1] for row in db.execute("PRAGMA index_list(activities)").fetchall()]

    assert "end_date" in cols
    assert date_val == "2025-07-01"
    assert "idx_activities_date" in indexes
    assert "idx_activities_type" in indexes
    assert "idx_activities_type_lower" in indexes


def test_plan_repository_folder_set_null_and_yearly_goals(isolated_db: Path) -> None:
    repo = PlanRepository()
    assert repo.add_folder("İzlenecekler")
    folder_id = repo.get_folders()[0].id

    plan = Plan(
        id=None,
        title="Matrix",
        description="Tekrar izle",
        scope="yearly",
        year=2026,
        month=0,
        status="planned",
        priority="high",
        created_at="2026-01-01 12:00:00",
        folder_id=folder_id,
    )
    assert repo.add_plan(plan)
    plans = repo.get_plans(folder_id=folder_id)
    assert len(plans) == 1
    plan_id = plans[0].id

    assert repo.update_plan_status(plan_id, "completed")
    assert repo.get_plan_by_id(plan_id).status == "completed"

    # SQLite ON DELETE SET NULL davranışı
    assert repo.delete_folder(folder_id)
    updated_plan = repo.get_plan_by_id(plan_id)
    assert updated_plan is not None and updated_plan.folder_id is None

    # Yıllık hedef upsert & silme
    assert repo.set_yearly_goal(2026, "Film", 12)
    assert repo.set_yearly_goal(2026, "Film", 20)
    goals = repo.get_yearly_goals(2026)
    assert len(goals) == 1 and goals[0]["target_count"] == 20
    assert repo.delete_yearly_goal(goals[0]["id"])
    assert repo.get_yearly_goals(2026) == []


def test_type_repository_crud_merge_and_settings(isolated_db: Path) -> None:
    act_repo = ActivityRepository()
    act_repo.check_and_migrate_schema()
    type_repo = TypeRepository()

    defaults = type_repo.get_all_types()
    assert "Film" in defaults and "Kitap" in defaults

    ok, _ = type_repo.add_type("Belgesel")
    assert ok is True
    dup_ok, dup_msg = type_repo.add_type("Belgesel")
    assert dup_ok is False and "mevcut" in dup_msg.lower()

    act_repo.add(Activity(id=None, type="Belgesel", name="Planet Earth", date="2026-03-01", comment="", rating=10))

    # Yeniden adlandırma
    renamed, _ = type_repo.update_type("Belgesel", "Doğa")
    assert renamed is True
    assert "Doğa" in type_repo.get_all_types()

    # Mevcut türe birleştirme
    merged, _ = type_repo.update_type("Doğa", "Film")
    assert merged is True
    items, count = act_repo.get_all_filtered(ActivityFilter(type_filter="Film", page=1, items_per_page=10))
    assert count == 1 and items[0].name == "Planet Earth"

    ok_del, _ = type_repo.delete_type("Doğa")
    assert ok_del is True

    # Ayarlar tablosu
    assert type_repo.set_setting("sample_key", "sample_val")
    assert type_repo.get_setting("sample_key") == "sample_val"
    assert type_repo.get_setting("missing_key") is None


def test_hidden_repository_lifecycle(isolated_db: Path) -> None:
    repo = HiddenRepository()
    assert repo.count() == 0
    assert repo.add("Film", "101", "Test Film")
    assert repo.add("Oyun", "202", "Test Oyun")
    assert repo.count() == 2
    assert repo.get_keys("Film") == {"101"}
    assert repo.clear()
    assert repo.count() == 0


def test_discover_cache_ttl_prefix_and_clear(isolated_db: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache = DiscoverCache()
    assert cache.set("showcase:film", {"items": [1, 2]}, ttl_sec=60)
    assert cache.set("detail:film:1", {"title": "Dune"}, ttl_sec=60)
    assert cache.get("showcase:film") == {"items": [1, 2]}

    assert cache.delete_prefix("showcase:")
    assert cache.get("showcase:film") is None
    assert cache.get("detail:film:1") == {"title": "Dune"}

    # Süre aşımı kontrolü
    future = time.time() + 120
    monkeypatch.setattr("database.discover_cache.time.time", lambda: future)
    assert cache.get("detail:film:1") is None

    assert cache.set("k1", {"v": 1}, ttl_sec=60)
    assert cache.clear()
    assert cache.get("k1") is None


def test_name_suggestions_and_ensure_type_exists_silent(
    isolated_db: Path, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    act_repo = ActivityRepository()
    act_repo.check_and_migrate_schema()
    type_repo = TypeRepository()

    for idx in range(15):
        act_repo.add(Activity(id=None, type="Film", name=f"Deneme Filmi {idx:02d}", date="2026-01-01", comment="", rating=8))
    act_repo.add(Activity(id=None, type="Kitap", name="Başka Eser", date="2026-01-02", comment="", rating=9))

    suggestions = act_repo.get_name_suggestions("deneme", limit=10)
    assert len(suggestions) == 10
    assert all("Deneme" in s for s in suggestions)
    assert len(act_repo.get_name_suggestions("", limit=5)) == 5

    with caplog.at_level(logging.ERROR):
        assert type_repo.ensure_type_exists("Film") is True
        assert type_repo.ensure_type_exists("Film") is True
        assert type_repo.ensure_type_exists("Podcast") is True
    assert "Podcast" in type_repo.get_all_types()
    assert not [rec for rec in caplog.records if rec.levelno >= logging.ERROR]


def test_discover_cache_purge_expired(isolated_db: Path) -> None:
    cache = DiscoverCache()
    now = time.time()
    with connection.get_db() as conn:
        conn.execute(
            "INSERT INTO discover_cache (cache_key, payload, expires_at, created_at) VALUES (?, ?, ?, ?)",
            ("stale", '{"old": true}', now - 10, now - 100),
        )
        conn.execute(
            "INSERT INTO discover_cache (cache_key, payload, expires_at, created_at) VALUES (?, ?, ?, ?)",
            ("fresh", '{"new": true}', now + 300, now),
        )
    deleted = cache.purge_expired()
    assert deleted == 1
    assert cache.get("stale") is None
    assert cache.get("fresh") == {"new": True}
