"""Offscreen QML duman testi: Main.qml tüm köprülerle temiz bir QApplication sürecinde hatasız ve uyarısız yüklenir."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

import pytest

pytestmark = pytest.mark.qml

_SMOKE_SCRIPT = r"""
import os
import sys
from pathlib import Path

from PySide6.QtCore import QSettings, QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication

# QSettings Windows kayıt defterine dokunmasın
settings_dir = Path(os.environ["FAALIYETTAKIP_HOME"]) / "settings"
settings_dir.mkdir(parents=True, exist_ok=True)
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(settings_dir))

import bridges
from database.connection import init_db
from database.repository import ActivityRepository
from utils import get_resource_path

QQuickStyle.setStyle("Basic")
app = QApplication([])
init_db()
ActivityRepository().check_and_migrate_schema()

engine = QQmlApplicationEngine()
warnings = []
engine.warnings.connect(lambda warns: warnings.extend(w.toString() for w in warns))

qml_dir = get_resource_path("qml")
engine.addImportPath(qml_dir)

activity_bridge = bridges.ActivityBridge()
stats_bridge = bridges.StatsBridge()
plan_bridge = bridges.PlanBridge()
discover_bridge = bridges.DiscoverBridge()
settings_bridge = bridges.SettingsBridge()
compare_bridge = bridges.CompareBridge()
app_bridge = bridges.AppBridge()
update_bridge = bridges.UpdateBridge()

ctx = engine.rootContext()
ctx.setContextProperty("activityBridge", activity_bridge)
ctx.setContextProperty("statsBridge", stats_bridge)
ctx.setContextProperty("planBridge", plan_bridge)
ctx.setContextProperty("discoverBridge", discover_bridge)
ctx.setContextProperty("settingsBridge", settings_bridge)
ctx.setContextProperty("compareBridge", compare_bridge)
ctx.setContextProperty("appBridge", app_bridge)
ctx.setContextProperty("updateBridge", update_bridge)

engine.load(QUrl.fromLocalFile(os.path.join(qml_dir, "Main.qml")))
app.processEvents()

roots = engine.rootObjects()
update_bridge.shutdown()
for obj in roots:
    obj.close()
engine.deleteLater()
app.processEvents()

if not roots:
    print("ERROR: Main.qml rootObjects boş", file=sys.stderr)
    sys.exit(2)
if warnings:
    for w in warnings:
        print(f"QML_WARNING: {w}", file=sys.stderr)
    sys.exit(3)
print("OK")
"""


def test_main_qml_loads_without_warnings(tmp_path: Path) -> None:
    """`test_discover_bridge` aynı süreçte `QCoreApplication` oluşturduğu için ayrı süreçte koşulur."""
    repo_root = Path(__file__).resolve().parents[1]
    env = {
        **os.environ,
        "QT_QPA_PLATFORM": "offscreen",
        "FAALIYETTAKIP_HOME": str(tmp_path / "home"),
        "FAALIYETTAKIP_NO_UPDATE_CHECK": "1",
        "PYTHONPATH": str(repo_root),
    }
    result = subprocess.run(
        [sys.executable, "-c", _SMOKE_SCRIPT],
        cwd=str(repo_root),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, (
        f"Main.qml duman testi başarısız (exit={result.returncode}).\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )
    assert "OK" in result.stdout
