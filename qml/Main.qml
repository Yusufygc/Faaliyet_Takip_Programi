// qml/Main.qml
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "theme"
import "components"
import "views"
import "modals"

ApplicationWindow {
    id: mainWindow

    visible: true
    width: 1200
    height: 800
    minimumWidth: 1060
    minimumHeight: 700
    title: appBridge.appTitle

    color: Theme.bgApp
    property int pendingConvertPlanId: 0

    // Açılıştaki renk geçiş animasyonlarını engelle; ilk frame sonrası aç.
    Timer {
        interval: 600
        running: true
        onTriggered: Theme.animEnabled = true
    }

    // --- Tema Durumu (Python <-> QML) ---
    Binding {
        target: Theme
        property: "isDark"
        value: settingsBridge.isDarkTheme
    }

    // --- Klavye Kısayolları ---
    Shortcut {
        sequence: "Ctrl+N"
        onActivated: {
            sidebar.activeIndex = 0
            viewStack.currentIndex = 0
            activityView.openAddModal()
        }
    }

    Shortcut {
        sequence: "Ctrl+1"
        onActivated: sidebar.activeIndex = 0
    }

    Shortcut {
        sequence: "Ctrl+2"
        onActivated: sidebar.activeIndex = 1
    }

    Shortcut {
        sequence: "Ctrl+3"
        onActivated: sidebar.activeIndex = 2
    }

    Shortcut {
        sequence: "Ctrl+4"
        onActivated: sidebar.activeIndex = 3
    }

    Shortcut {
        sequence: "Ctrl+5"
        onActivated: sidebar.activeIndex = 4
    }

    Shortcut {
        sequence: "Ctrl+6"
        onActivated: sidebar.activeIndex = 5
    }

    // Sol menüdeki seçim (tıklama, Ctrl+1..6, "Ayarları Aç" vb.) sayfa yığınını her zaman izler
    Connections {
        target: sidebar
        function onActiveIndexChanged() {
            viewStack.currentIndex = sidebar.activeIndex
        }
    }

    // --- Ana Düzen: Sol Menü + Sayfa İçerik Alanı ---
    RowLayout {
        anchors.fill: parent
        spacing: 0

        // Sol Menü
        Sidebar {
            id: sidebar
            Layout.preferredWidth: sidebar.implicitWidth
            Layout.fillHeight: true
            onNavigate: function(index, route) {
                viewStack.currentIndex = index
            }
        }

        // Sayfa Stack Alanı (ilk sayfa dışındakiler ilk ziyarette oluşturulur)
        StackLayout {
            id: viewStack
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: 0  // sidebar.activeIndex ile Connections üzerinden eşlenir (bağlama, ilk imperatif atamada bozulurdu)

            // 0: Faaliyetler Listesi
            ActivityListView {
                id: activityView
                function openAddModal() {
                    mainWindow.pendingConvertPlanId = 0
                    // ActivityListView içindeki activityFormModal'ı aç
                    for (var i = 0; i < children.length; i++) {
                        if (children[i].openAdd !== undefined) {
                            children[i].openAdd()
                            break
                        }
                    }
                }
            }

            // 1: İstatistikler & PDF
            Loader {
                id: statsLoader
                property bool wasShown: false
                active: wasShown || viewStack.currentIndex === 1
                onActiveChanged: if (active) wasShown = true
                sourceComponent: StatsView {}
            }

            // 2: Hedefler & Planlar
            Loader {
                id: plansLoader
                property bool wasShown: false
                active: wasShown || viewStack.currentIndex === 2
                onActiveChanged: if (active) wasShown = true
                sourceComponent: PlansView {}
            }

            // 3: Keşfet & Öneriler
            Loader {
                id: discoverLoader
                property bool wasShown: false
                active: wasShown || viewStack.currentIndex === 3
                onActiveChanged: if (active) wasShown = true
                sourceComponent: DiscoverView {}
            }

            // 4: Dönem Karşılaştırma
            Loader {
                id: compareLoader
                property bool wasShown: false
                active: wasShown || viewStack.currentIndex === 4
                onActiveChanged: if (active) wasShown = true
                sourceComponent: CompareView {}
            }

            // 5: Ayarlar & Tür Yönetimi
            Loader {
                id: settingsLoader
                property bool wasShown: false
                active: wasShown || viewStack.currentIndex === 5
                onActiveChanged: if (active) wasShown = true
                sourceComponent: SettingsView {}
            }
        }
    }

    // Listem (Sırada & Hedefler) sayfasından Faaliyete Aktar köprüsü
    Connections {
        target: plansLoader.item
        function onConvertToActivity(planId, cat, title) {
            mainWindow.pendingConvertPlanId = planId
            sidebar.activeIndex = 0
            viewStack.currentIndex = 0
            for (var i = 0; i < activityView.children.length; i++) {
                if (activityView.children[i].openAdd !== undefined) {
                    activityView.children[i].openAdd(cat, title, 0)
                    break
                }
            }
        }
    }

    // Keşfet sayfasından hızlı ekleme: formu önceden doldurarak aç
    Connections {
        target: discoverLoader.item
        function onOpenSettingsRequested() {
            sidebar.activeIndex = 5
            viewStack.currentIndex = 5
        }
        function onQuickAddActivity(cat, title, rating) {
            mainWindow.pendingConvertPlanId = 0
            sidebar.activeIndex = 0
            viewStack.currentIndex = 0
            for (var i = 0; i < activityView.children.length; i++) {
                if (activityView.children[i].openAdd !== undefined) {
                    activityView.children[i].openAdd(cat, title, rating)
                    break
                }
            }
        }
    }

    // --- Uygulama İçi Güncelleme Penceresi ---
    UpdateModal { }

    // --- Sağ Alt Toast Bildirim Balonu ---
    ToastNotification {
        id: globalToast
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.margins: 24
        z: 9999
    }

    // --- Backend Sinyal Bağlantıları & Toast Yönlendirmeleri ---
    Connections {
        target: appBridge
        function onToastRequested(type, title, msg) {
            globalToast.show(type, title, msg)
        }
    }

    Connections {
        target: activityBridge
        function onActivitySaved(success, msg, actId) {
            globalToast.show(success ? "success" : "error", success ? "Başarılı" : "Hata", msg)
            if (success) {
                statsBridge.loadStats(statsBridge.datePrefix, statsBridge.isYearOnly, statsBridge.isAllTime)
                planBridge.loadYearlyGoals()
                discoverBridge.invalidateUserCaches()
                if (mainWindow.pendingConvertPlanId > 0) {
                    planBridge.updateStatus(mainWindow.pendingConvertPlanId, "completed")
                    mainWindow.pendingConvertPlanId = 0
                }
            }
        }
        function onActivityDeleted(success, msg) {
            globalToast.show(success ? "success" : "error", success ? "Silindi" : "Hata", msg)
            if (success) {
                statsBridge.loadStats(statsBridge.datePrefix, statsBridge.isYearOnly, statsBridge.isAllTime)
                planBridge.loadYearlyGoals()
                discoverBridge.invalidateUserCaches()
            }
        }
        function onErrorOccurred(err) {
            globalToast.show("error", "Hata", err)
        }
    }

    Connections {
        target: statsBridge
        function onPdfExportResult(success, msg, filePath) {
            globalToast.show(
                success ? "success" : "error",
                success ? "PDF Hazırlandı" : "PDF Hatası",
                msg
            )
            if (success && filePath) {
                appBridge.openFile(filePath)
            }
        }
    }

    Connections {
        target: planBridge
        function onPlanSaved(success, msg) {
            globalToast.show(success ? "success" : "error", success ? "Kaydedildi" : "Hata", msg)
            if (success) {
                discoverBridge.invalidateUserCaches()
            }
        }
        function onFolderSaved(success, msg) {
            globalToast.show(success ? "success" : "error", success ? "Klasör İşlemi" : "Hata", msg)
        }
    }

    Connections {
        target: settingsBridge
        function onNotification(type, title, msg) {
            globalToast.show(type, title, msg)
        }
    }

    Connections {
        target: discoverBridge
        function onNotification(type, title, msg) {
            globalToast.show(type, title, msg)
        }
        function onPlanAdded() {
            planBridge.loadFolders()
            planBridge.loadPlans()
        }
        function onErrorOccurred(err) {
            globalToast.show("warning", "Bilgi", err)
        }
    }
}
