# main.py
import sys
import os

# --- PySide6 / Qt6 Platform Eklentisi & OpenSSL DLL Yolu Yapılandırması ---
if sys.platform == "win32":
    # 1. Conda OpenSSL (Library/bin) önceliği ayarla
    env_dir = sys.prefix
    lib_bin = os.path.join(env_dir, "Library", "bin")
    if os.path.exists(lib_bin):
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(lib_bin)
            except Exception:
                pass
        # Library/bin'i PATH'in en başına al ve mingw64 çakışmalarını önle
        raw_paths = os.environ.get("PATH", "").split(os.pathsep)
        clean_paths = [p for p in raw_paths if "mingw64" not in p.lower()]
        os.environ["PATH"] = os.pathsep.join([lib_bin] + clean_paths)

import PySide6
pyside_dir = os.path.dirname(PySide6.__file__)
plugins_dir = os.path.join(pyside_dir, "plugins")
platforms_dir = os.path.join(plugins_dir, "platforms")

os.environ["QT_PLUGIN_PATH"] = plugins_dir
os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = platforms_dir

if sys.platform == "win32" and hasattr(os, "add_dll_directory"):
    try:
        os.add_dll_directory(pyside_dir)
        if os.path.exists(platforms_dir):
            os.add_dll_directory(platforms_dir)
    except Exception:
        pass

from PySide6.QtGui import QIcon, QGuiApplication
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtCore import QUrl, Qt, QTimer


from constants import APP_NAME, APP_TITLE, VERSION
from database.connection import init_db
from database.repository import ActivityRepository
from diagnostics import (
    format_crash_report,
    install_diagnostics,
    shutdown_diagnostics,
    write_crash_log,
)
from utils import get_resource_path
from logger_setup import logger, set_debug_mode, shutdown_logging
import bridges

STARTUP_UPDATE_CHECK_DELAY_MS = 3000


def log_error(msg):
    """Geriye dönük uyumluluk için çökme günlüğüne yazar."""
    write_crash_log(msg)


def main():
    try:
        if "--debug" in sys.argv:
            set_debug_mode(True)
        install_diagnostics()

        # High DPI ölçekleme desteği
        QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        QQuickStyle.setStyle("Basic")

        app = QApplication(sys.argv)
        app.setApplicationName(APP_NAME)
        app.setApplicationDisplayName(APP_TITLE)
        app.setApplicationVersion(VERSION)
        app.setOrganizationName("MYY Yazilim")

        # Uygulama İkonu (çalışma zamanı pencere/görev çubuğu ikonu; icons/icon.ico kararlı exe özetini korur)
        icon_path = get_resource_path(os.path.join("assets", "icons", "app_logo.png"))
        if not os.path.exists(icon_path):
            icon_path = get_resource_path(os.path.join("icons", "icon.ico"))
        if not os.path.exists(icon_path):
            icon_path = get_resource_path(os.path.join("icons", "icon.png"))
        if os.path.exists(icon_path):
            app.setWindowIcon(QIcon(icon_path))

        # Veritabanı ve Şema Migration Başlatma
        init_db()
        repo = ActivityRepository()
        repo.check_and_migrate_schema()

        # QML Engine ve Köprülerin Başlatılması
        engine = QQmlApplicationEngine()
        engine.warnings.connect(
            lambda warnings: [logger.warning("QML uyarısı: %s", w.toString()) for w in warnings]
        )

        qml_dir = get_resource_path("qml")
        engine.addImportPath(qml_dir)

        # Bridge Nesneleri
        activity_bridge = bridges.ActivityBridge()
        stats_bridge = bridges.StatsBridge()
        plan_bridge = bridges.PlanBridge()
        discover_bridge = bridges.DiscoverBridge()
        settings_bridge = bridges.SettingsBridge()
        compare_bridge = bridges.CompareBridge()
        app_bridge = bridges.AppBridge()
        update_bridge = bridges.UpdateBridge()
        update_bridge.quitRequested.connect(app.quit)
        app.aboutToQuit.connect(update_bridge.shutdown)
        app.aboutToQuit.connect(shutdown_diagnostics)
        app.aboutToQuit.connect(shutdown_logging)

        # QML Context Enjeksiyonu
        ctx = engine.rootContext()
        ctx.setContextProperty("activityBridge", activity_bridge)
        ctx.setContextProperty("statsBridge", stats_bridge)
        ctx.setContextProperty("planBridge", plan_bridge)
        ctx.setContextProperty("discoverBridge", discover_bridge)
        ctx.setContextProperty("settingsBridge", settings_bridge)
        ctx.setContextProperty("compareBridge", compare_bridge)
        ctx.setContextProperty("appBridge", app_bridge)
        ctx.setContextProperty("updateBridge", update_bridge)

        # Main QML Dosyasını Yükle
        main_qml_path = os.path.join(qml_dir, "Main.qml")
        engine.load(QUrl.fromLocalFile(main_qml_path))

        if not engine.rootObjects():
            logger.error("QML root objects oluşturulamadı. Main.qml yüklenemedi.")
            sys.exit(-1)

        logger.info(f"{APP_NAME} v{VERSION} (PySide6 + QML) başarıyla başlatıldı.")
        # Açılış güncelleme denetimi pencere çizildikten sonra (testler/içe aktarma ağa çıkmasın)
        QTimer.singleShot(STARTUP_UPDATE_CHECK_DELAY_MS, update_bridge.startupCheck)
        sys.exit(app.exec())

    except Exception:
        err = format_crash_report(*sys.exc_info(), context="fatal_startup")
        logger.critical("Fatal Startup Error", exc_info=True)
        log_error(err)
        if sys.stderr is not None:
            print(err, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()