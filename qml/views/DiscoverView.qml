// qml/views/DiscoverView.qml
import QtQuick
import QtQuick.Controls
import "../theme"
import "../components"
import "../modals"

Rectangle {
    id: root

    color: Theme.bgApp

    signal quickAddActivity(string category, string title, real rating)
    signal openSettingsRequested()

    property string lastCatalogContext: ""

    ListModel {
        id: catalogModel
    }

    function toModelRow(it) {
        return {
            itemId: (it && it.id !== undefined && it.id !== null) ? String(it.id) : "",
            title: (it && it.title) ? String(it.title) : "",
            category: (it && it.category) ? String(it.category) : discoverBridge.activeCategory,
            poster: (it && (it.poster || it.image)) ? String(it.poster || it.image) : "",
            image: (it && (it.image || it.poster)) ? String(it.image || it.poster) : "",
            rating: (it && it.rating) ? Number(it.rating) : 0,
            year: (it && it.year) ? String(it.year) : "",
            overview: (it && it.overview) ? String(it.overview) : "",
            genre: (it && it.genre) ? String(it.genre) : "",
            reason: (it && it.reason) ? String(it.reason) : "",
            adult: Boolean(it && it.adult)
        }
    }

    function toCardObj(row) {
        return {
            id: row.itemId,
            title: row.title,
            category: row.category,
            poster: row.poster,
            image: row.image,
            rating: row.rating,
            year: row.year,
            overview: row.overview,
            genre: row.genre,
            reason: row.reason,
            adult: row.adult
        }
    }

    function replaceCatalogModel(list, preserveScroll) {
        var ctx = discoverBridge.activeCategory + "|" + discoverBridge.activePeriod + "|" + discoverBridge.searchQuery
        var sameCtx = (ctx === root.lastCatalogContext)
        var savedY = (preserveScroll && sameCtx) ? discoverGrid.contentY : 0
        root.lastCatalogContext = ctx
        catalogModel.clear()
        var arr = list || []
        for (var i = 0; i < arr.length; i++)
            catalogModel.append(root.toModelRow(arr[i]))
        Qt.callLater(function() {
            var maxY = Math.max(0, discoverGrid.contentHeight - discoverGrid.height)
            discoverGrid.contentY = Math.max(0, Math.min(savedY, maxY))
        })
    }

    Component.onCompleted: {
        discoverBridge.openShowcase()
        if (discoverBridge.items && discoverBridge.items.length > 0)
            replaceCatalogModel(discoverBridge.items, false)
    }

    function handleQuickAdd(category, title, rating) {
        root.quickAddActivity(category, title, rating)
    }

    function shortPeriodLabel(key, fallbackName) {
        var map = {
            "this_month": discoverBridge.activeCategory === "Kitap" ? "Bu Yıl" : "Bu Ay",
            "new_releases": "Yeni",
            "all_time_best": "En İyiler",
            "must_see": "Popüler",
            "cult_classics": "Kült",
            "hidden_gems": "Gizli Hazine",
            "last_year": "Geçen Yıl",
            "upcoming": "Yakında"
        }
        return map[key] || fallbackName
    }

    function activePeriodDescription() {
        if (discoverBridge.viewMode === "search")
            return "“" + discoverBridge.searchQuery + "” için " + discoverBridge.activeCategory + " arama sonuçları"
        if (discoverBridge.viewMode === "showcase")
            return discoverBridge.tasteSummary || "Film, Dizi, Oyun ve Kitap dünyasından kişisel seçkiler"
        var ps = discoverBridge.periods
        for (var i = 0; i < ps.length; i++) {
            if (ps[i].key === discoverBridge.activePeriod)
                return ps[i].description
        }
        return "Kategori ve filtrelere göre keşfet"
    }

    function openPreview(item) {
        previewModal.openWith(item)
        discoverBridge.fetchItemDetails(item.category, item.id)
    }

    Connections {
        target: discoverBridge
        function onSearchQueryChanged() {
            if (searchInput.text !== discoverBridge.searchQuery)
                searchInput.text = discoverBridge.searchQuery
        }
        function onViewModeChanged() {
            if (discoverBridge.viewMode !== "catalog")
                filterPopover.close()
        }
        function onRandomRecommendationFound(item) {
            randomPickModal.openWith(item)
        }
        function onRecommendationsLoaded(list) {
            root.replaceCatalogModel(list, true)
        }
        function onItemsAppended(newList) {
            var arr = newList || []
            for (var i = 0; i < arr.length; i++)
                catalogModel.append(root.toModelRow(arr[i]))
        }
    }

    Shortcut {
        sequence: "Escape"
        enabled: filterPopover.visible
        onActivated: filterPopover.close()
    }

    Column {
        anchors.fill: parent
        anchors.margins: 28
        spacing: 14

        // --- 1. Üst Başlık & Rastgele Aksiyonlar ---
        Item {
            id: headerItem
            width: parent.width
            height: 44

            Column {
                anchors.left: parent.left
                anchors.right: headerActions.left
                anchors.rightMargin: 16
                anchors.verticalCenter: parent.verticalCenter
                spacing: 3

                Text {
                    text: "Keşfet"
                    font.pixelSize: Theme.fontTitle
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                }

                Text {
                    width: parent.width
                    text: root.activePeriodDescription()
                    font.pixelSize: Theme.fontSm
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                    elide: Text.ElideRight
                }
            }

            Row {
                id: headerActions
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                spacing: 8

                CustomButton {
                    text: "Listem'den Seç"
                    icon: Icons.bookmark
                    variant: "secondary"
                    fontSize: Theme.fontSm
                    onClicked: discoverBridge.getRandomRecommendation(discoverBridge.activeCategory, true)
                }

                CustomButton {
                    text: "Rastgele Öneri"
                    icon: Icons.random
                    variant: "primary"
                    fontSize: Theme.fontSm
                    busy: discoverBridge.isLoading
                    onClicked: discoverBridge.getRandomRecommendation(discoverBridge.activeCategory, false)
                }
            }
        }

        // --- 2. Kategori Sekmeleri + Arama ---
        Item {
            id: tabsArea
            width: parent.width
            height: 38

            Rectangle {
                id: tabsRow
                height: 38
                implicitWidth: segRow.implicitWidth + 6
                radius: Theme.radiusMd
                color: Theme.bgCard
                border.color: Theme.borderSubtle
                border.width: 1

                Row {
                    id: segRow
                    anchors.centerIn: parent
                    spacing: 2

                    Repeater {
                        model: [
                            { "name": "Film",  "icon": Icons.film },
                            { "name": "Dizi",  "icon": Icons.tv },
                            { "name": "Oyun",  "icon": Icons.game },
                            { "name": "Kitap", "icon": Icons.book }
                        ]

                        Rectangle {
                            height: 32
                            implicitWidth: 102
                            radius: Theme.radiusSm
                            property bool isActive: discoverBridge.activeCategory === modelData.name
                            color: isActive ? Theme.bgCardElevated : (catMouse.containsMouse ? Qt.rgba(Theme.bgCardElevated.r, Theme.bgCardElevated.g, Theme.bgCardElevated.b, 0.5) : "transparent")
                            border.color: isActive ? Theme.borderLight : "transparent"
                            border.width: isActive ? 1 : 0

                            Behavior on color { ColorAnimation { duration: Theme.animFast } }

                            Row {
                                anchors.centerIn: parent
                                spacing: 7

                                Icon {
                                    name: modelData.icon
                                    size: 13
                                    color: parent.parent.isActive ? Theme.primaryLight : Theme.textMuted
                                    anchors.verticalCenter: parent.verticalCenter
                                }

                                Text {
                                    text: modelData.name
                                    font.pixelSize: Theme.fontSm
                                    font.weight: parent.parent.isActive ? Font.DemiBold : Font.Normal
                                    font.family: Theme.fontFamily
                                    color: parent.parent.isActive ? Theme.textPrimary : Theme.textSecondary
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                            }

                            MouseArea {
                                id: catMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: discoverBridge.setCategory(modelData.name)
                            }
                        }
                    }
                }
            }

            CustomTextField {
                id: searchInput
                anchors.right: parent.right
                width: Math.max(200, Math.min(340, tabsArea.width - tabsRow.width - 20))
                placeholderText: "Başlık ara (" + discoverBridge.activeCategory + ")..."
                icon: Icons.search
                onTextEdited: function(txt) {
                    if (txt === "") {
                        searchDebounce.stop()
                        discoverBridge.setSearchQuery("")
                    } else {
                        searchDebounce.restart()
                    }
                }
                onAccepted: {
                    searchDebounce.stop()
                    discoverBridge.setSearchQuery(text)
                }
            }

            Timer {
                id: searchDebounce
                interval: 420
                onTriggered: discoverBridge.setSearchQuery(searchInput.text)
            }
        }

        // --- 3. Akış Pill'leri & Kompakt Kontrol Çubuğu ---
        Item {
            id: controlsRow
            width: parent.width
            height: 36

            // Sol: Kaydırılabilir Akış / Dönem Pill'leri
            Item {
                anchors.left: parent.left
                anchors.right: rightControls.left
                anchors.rightMargin: 10
                anchors.verticalCenter: parent.verticalCenter
                height: 32

                Flickable {
                    id: periodFlick
                    anchors.fill: parent
                    contentWidth: periodRow.implicitWidth
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds

                    Row {
                        id: periodRow
                        spacing: 4
                        height: 32

                        // "Sana Özel" Vitrin Pill'i
                        Rectangle {
                            readonly property bool active: discoverBridge.viewMode === "showcase"
                            height: 30
                            implicitWidth: showcasePillRow.implicitWidth + 18
                            radius: 15
                            anchors.verticalCenter: parent.verticalCenter
                            color: active ? Theme.primary : (scMouse.containsMouse ? Theme.bgCardElevated : Theme.bgCard)
                            border.color: active ? Theme.primary : Theme.borderSubtle
                            border.width: 1

                            Behavior on color { ColorAnimation { duration: Theme.animFast } }

                            Row {
                                id: showcasePillRow
                                anchors.centerIn: parent
                                spacing: 5

                                Icon {
                                    name: Icons.wand
                                    size: 11
                                    color: parent.parent.active ? Theme.textOnFilled(Theme.primary) : Theme.primaryLight
                                    anchors.verticalCenter: parent.verticalCenter
                                }

                                Text {
                                    text: "Sana Özel"
                                    font.pixelSize: Theme.fontXs
                                    font.weight: parent.parent.active ? Font.DemiBold : Font.Medium
                                    font.family: Theme.fontFamily
                                    color: parent.parent.active ? Theme.textOnFilled(Theme.primary) : Theme.textPrimary
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                            }

                            MouseArea {
                                id: scMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: discoverBridge.openShowcase()
                            }
                        }

                        Rectangle {
                            width: 1
                            height: 16
                            color: Theme.borderSubtle
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        // Katalog Dönem Pill'leri
                        Repeater {
                            model: {
                                var out = []
                                var ps = discoverBridge.periods
                                for (var i = 0; i < ps.length; i++) {
                                    if (ps[i].key !== "for_you")
                                        out.push(ps[i])
                                }
                                return out
                            }

                            Rectangle {
                                readonly property bool active: discoverBridge.viewMode === "catalog" && discoverBridge.activePeriod === modelData.key
                                height: 30
                                implicitWidth: pLabel.implicitWidth + 14
                                radius: 15
                                anchors.verticalCenter: parent.verticalCenter
                                color: active ? Theme.bgCardElevated : (pMouse.containsMouse ? Qt.rgba(Theme.bgCardElevated.r, Theme.bgCardElevated.g, Theme.bgCardElevated.b, 0.55) : "transparent")
                                border.color: active ? Theme.borderLight : "transparent"
                                border.width: active ? 1 : 0

                                Behavior on color { ColorAnimation { duration: Theme.animFast } }

                                Text {
                                    id: pLabel
                                    anchors.centerIn: parent
                                    text: root.shortPeriodLabel(modelData.key, modelData.name)
                                    font.pixelSize: Theme.fontXs
                                    font.weight: parent.active ? Font.DemiBold : Font.Normal
                                    font.family: Theme.fontFamily
                                    color: parent.active ? Theme.textPrimary : Theme.textSecondary
                                }

                                MouseArea {
                                    id: pMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: discoverBridge.openCatalog(modelData.key)
                                }
                            }
                        }
                    }
                }

                // Taşan pill'ler için sağ yumuşak geçiş (fade)
                Rectangle {
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.bottom: parent.bottom
                    width: 32
                    visible: periodFlick.contentWidth > periodFlick.width && periodFlick.contentX < periodFlick.contentWidth - periodFlick.width - 2
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0.0; color: Qt.rgba(Theme.bgApp.r, Theme.bgApp.g, Theme.bgApp.b, 0.0) }
                        GradientStop { position: 1.0; color: Theme.bgApp }
                    }
                }
            }

            // Sağ: Kompakt Aksiyonlar
            Row {
                id: rightControls
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                spacing: 8

                // Eklediklerimi gizle toggle pill
                Rectangle {
                    id: hideOwnedPill
                    height: 32
                    implicitWidth: hideRow.implicitWidth + 18
                    radius: Theme.radiusMd
                    color: discoverBridge.hideOwned ? Theme.primaryGlow : (hoMouse.containsMouse ? Theme.bgCardElevated : Theme.bgCard)
                    border.color: discoverBridge.hideOwned ? Theme.primary : Theme.borderSubtle
                    border.width: 1

                    Row {
                        id: hideRow
                        anchors.centerIn: parent
                        spacing: 6

                        Icon {
                            name: discoverBridge.hideOwned ? Icons.eye_slash : Icons.eye
                            size: 11
                            color: discoverBridge.hideOwned ? Theme.primaryLight : Theme.textMuted
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        Text {
                            text: "Eklediklerimi gizle"
                            font.pixelSize: Theme.fontXs
                            font.weight: discoverBridge.hideOwned ? Font.DemiBold : Font.Normal
                            font.family: Theme.fontFamily
                            color: discoverBridge.hideOwned ? Theme.primaryLight : Theme.textSecondary
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    MouseArea {
                        id: hoMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: discoverBridge.setHideOwned(!discoverBridge.hideOwned)
                    }
                }

                // Filtreler Popover Butonu (Katalog modunda)
                Rectangle {
                    id: filterBtn
                    visible: discoverBridge.viewMode === "catalog"
                    height: 32
                    implicitWidth: filterBtnRow.implicitWidth + 18
                    radius: Theme.radiusMd
                    color: (filterPopover.visible || discoverBridge.activeFilterCount > 0) ? Theme.primaryGlow : (fbMouse.containsMouse ? Theme.bgCardElevated : Theme.bgCard)
                    border.color: (filterPopover.visible || discoverBridge.activeFilterCount > 0) ? Theme.primary : Theme.borderSubtle
                    border.width: 1

                    Row {
                        id: filterBtnRow
                        anchors.centerIn: parent
                        spacing: 6

                        Icon {
                            name: Icons.sliders
                            size: 11
                            color: discoverBridge.activeFilterCount > 0 ? Theme.primaryLight : Theme.textSecondary
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        Text {
                            text: "Filtreler"
                            font.pixelSize: Theme.fontXs
                            font.weight: discoverBridge.activeFilterCount > 0 ? Font.DemiBold : Font.Normal
                            font.family: Theme.fontFamily
                            color: discoverBridge.activeFilterCount > 0 ? Theme.primaryLight : Theme.textPrimary
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        Rectangle {
                            visible: discoverBridge.activeFilterCount > 0
                            height: 16
                            width: Math.max(16, cntTxt.implicitWidth + 8)
                            radius: 8
                            color: Theme.primary
                            anchors.verticalCenter: parent.verticalCenter

                            Text {
                                id: cntTxt
                                anchors.centerIn: parent
                                text: discoverBridge.activeFilterCount
                                font.pixelSize: 10
                                font.bold: true
                                color: "#FFFFFF"
                            }
                        }
                    }

                    MouseArea {
                        id: fbMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: filterPopover.visible ? filterPopover.close() : filterPopover.open()
                    }

                    DiscoverFilterPopover {
                        id: filterPopover
                        x: parent.width - width
                        y: parent.height + 6
                    }
                }

                // Sırala (Katalog / Arama modunda)
                CustomComboBox {
                    id: sortCombo
                    visible: discoverBridge.viewMode !== "showcase"
                    width: 126
                    height: 32
                    textRole: "name"
                    readonly property var options: [
                        { "key": "default", "name": "Varsayılan" },
                        { "key": "rating",  "name": "Puan (yüksek)" },
                        { "key": "year",    "name": "Yıl (yeni)" },
                        { "key": "title",   "name": "Ad (A-Z)" }
                    ]
                    model: options
                    currentIndex: {
                        for (var i = 0; i < options.length; i++)
                            if (options[i].key === discoverBridge.sortMode) return i
                        return 0
                    }
                    onActivated: discoverBridge.setSortMode(options[currentIndex].key)
                }

                // Yenile
                IconButton {
                    size: 32
                    iconSize: 12
                    icon: Icons.refresh
                    tip: "Yenile (önbelleği atlayıp yeniden çek)"
                    onClicked: discoverBridge.refresh()
                }
            }
        }

        // --- 4. Aktif Filtre Chip Şeridi ---
        Flow {
            id: chipsBar
            width: parent.width
            spacing: 6
            visible: discoverBridge.viewMode === "catalog" && discoverBridge.activeFilterChips.length > 0

            Repeater {
                model: discoverBridge.activeFilterChips

                Rectangle {
                    height: 26
                    implicitWidth: chipRow.implicitWidth + 16
                    radius: 13
                    color: Theme.primaryGlow
                    border.color: Qt.rgba(Theme.primary.r, Theme.primary.g, Theme.primary.b, 0.45)
                    border.width: 1

                    Row {
                        id: chipRow
                        anchors.centerIn: parent
                        spacing: 6

                        Text {
                            text: modelData.label
                            font.pixelSize: Theme.fontXs - 1
                            font.weight: Font.Medium
                            font.family: Theme.fontFamily
                            color: Theme.primaryLight
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        Icon {
                            name: Icons.close
                            size: 9
                            color: Theme.primaryLight
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: discoverBridge.removeFilterChip(modelData.key)
                    }
                }
            }

            Rectangle {
                height: 26
                implicitWidth: clearTxt.implicitWidth + 14
                radius: 13
                color: clearHover.containsMouse ? Theme.bgCardElevated : "transparent"

                Text {
                    id: clearTxt
                    anchors.centerIn: parent
                    text: "Temizle"
                    font.pixelSize: Theme.fontXs - 1
                    font.weight: Font.Medium
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                }

                MouseArea {
                    id: clearHover
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: discoverBridge.clearAllFilters()
                }
            }
        }

        // --- 5. Ana İçerik Alanı (Vitrin veya Katalog) ---
        Item {
            width: parent.width
            height: parent.height - headerItem.height - tabsArea.height - controlsRow.height - (chipsBar.visible ? chipsBar.height + parent.spacing : 0) - 3 * parent.spacing
            clip: true

            // ---------------- A. VİTRİN MODU ("Sana Özel") ----------------
            Item {
                anchors.fill: parent
                visible: discoverBridge.viewMode === "showcase"

                BusyIndicator {
                    anchors.centerIn: parent
                    running: discoverBridge.isLoadingShowcase
                    visible: discoverBridge.isLoadingShowcase
                    z: 10
                }

                EmptyState {
                    anchors.centerIn: parent
                    visible: !discoverBridge.isLoadingShowcase && discoverBridge.showcaseShelves.length === 0
                    icon: Icons.wand
                    title: discoverBridge.missingKey !== "" ? (discoverBridge.missingKey + " Anahtarı Eksik") : "Vitrin Oluşturulamadı"
                    description: discoverBridge.missingKey !== ""
                        ? ("Bu kategori için " + discoverBridge.missingKey + " API anahtarı gerekiyor. Ayarlar sayfasından ekleyebilirsiniz.")
                        : (discoverBridge.emptyHint !== "" ? discoverBridge.emptyHint : "Şu an öneri şeridi getirilemedi. İnternet bağlantınızı kontrol edip yenileyin.")
                    actionText: discoverBridge.missingKey !== "" ? "Ayarları Aç" : "Yenile"
                    onActionClicked: {
                        if (discoverBridge.missingKey !== "") root.openSettingsRequested()
                        else discoverBridge.openShowcase(true)
                    }
                }

                Flickable {
                    id: showcaseFlick
                    anchors.fill: parent
                    visible: !discoverBridge.isLoadingShowcase && discoverBridge.showcaseShelves.length > 0
                    contentWidth: width
                    contentHeight: showcaseCol.implicitHeight + 28
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds

                    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                    Column {
                        id: showcaseCol
                        width: showcaseFlick.width
                        spacing: 28

                        // Profil yoksa yumuşak onboarding şeridi
                        Rectangle {
                            visible: !discoverBridge.hasProfile
                            width: parent.width
                            height: 44
                            radius: Theme.radiusMd
                            color: Theme.primaryGlow
                            border.color: Qt.rgba(Theme.primary.r, Theme.primary.g, Theme.primary.b, 0.35)
                            border.width: 1

                            Row {
                                anchors.left: parent.left
                                anchors.leftMargin: 14
                                anchors.right: parent.right
                                anchors.rightMargin: 14
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 10

                                Icon {
                                    name: Icons.wand
                                    size: 13
                                    color: Theme.primaryLight
                                    anchors.verticalCenter: parent.verticalCenter
                                }

                                Text {
                                    width: parent.width - 26
                                    text: "Kişiselleştirilmiş öneriler için bu kategorideki birkaç faaliyetine 8 ve üzeri puan ver."
                                    font.pixelSize: Theme.fontSm
                                    font.family: Theme.fontFamily
                                    color: Theme.textPrimary
                                    elide: Text.ElideRight
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                            }
                        }

                        // Kürasyon Şeritleri
                        Repeater {
                            model: discoverBridge.showcaseShelves

                            Column {
                                width: showcaseCol.width
                                spacing: 12

                                readonly property bool isGameShelf: discoverBridge.activeCategory === "Oyun"
                                readonly property int shelfCardWidth: isGameShelf ? 296 : 186
                                readonly property int shelfHeight: isGameShelf ? (Math.round(shelfCardWidth * 9.0 / 16.0) + 116) : (Math.round(shelfCardWidth * 1.5) + 124)

                                // Şerit Başlığı + Kaydırma Okları + Tümünü Gör
                                Item {
                                    width: parent.width
                                    height: 36

                                    Column {
                                        anchors.left: parent.left
                                        anchors.right: shelfActions.left
                                        anchors.rightMargin: 12
                                        anchors.verticalCenter: parent.verticalCenter
                                        spacing: 2

                                        Text {
                                            text: modelData.title
                                            font.pixelSize: Theme.fontLg
                                            font.weight: Font.DemiBold
                                            font.family: Theme.fontFamily
                                            color: Theme.textPrimary
                                            elide: Text.ElideRight
                                            width: parent.width
                                        }

                                        Text {
                                            visible: (modelData.subtitle || "") !== ""
                                            text: modelData.subtitle || ""
                                            font.pixelSize: Theme.fontXs
                                            font.family: Theme.fontFamily
                                            color: Theme.textMuted
                                            elide: Text.ElideRight
                                            width: parent.width
                                        }
                                    }

                                    Row {
                                        id: shelfActions
                                        anchors.right: parent.right
                                        anchors.verticalCenter: parent.verticalCenter
                                        spacing: 6

                                        IconButton {
                                            size: 28
                                            iconSize: 10
                                            icon: Icons.chevron_left
                                            tip: "Sola kaydır"
                                            enabled: shelfList.contentX > 2
                                            onClicked: shelfList.contentX = Math.max(0, shelfList.contentX - (shelfCardWidth + 16) * 2)
                                        }

                                        IconButton {
                                            size: 28
                                            iconSize: 10
                                            icon: Icons.chevron_right
                                            tip: "Sağa kaydır"
                                            enabled: shelfList.contentWidth > shelfList.width && shelfList.contentX < shelfList.contentWidth - shelfList.width - 2
                                            onClicked: shelfList.contentX = Math.min(Math.max(0, shelfList.contentWidth - shelfList.width), shelfList.contentX + (shelfCardWidth + 16) * 2)
                                        }

                                        Rectangle {
                                            visible: (modelData.targetPeriod || "") !== ""
                                            height: 28
                                            implicitWidth: seeAllRow.implicitWidth + 16
                                            radius: Theme.radiusSm
                                            color: seeAllMouse.containsMouse ? Theme.bgCardElevated : "transparent"

                                            Row {
                                                id: seeAllRow
                                                anchors.centerIn: parent
                                                spacing: 5

                                                Text {
                                                    text: "Tümünü Gör"
                                                    font.pixelSize: Theme.fontXs
                                                    font.weight: Font.Medium
                                                    font.family: Theme.fontFamily
                                                    color: Theme.primaryLight
                                                    anchors.verticalCenter: parent.verticalCenter
                                                }

                                                Icon {
                                                    name: Icons.arrow_right
                                                    size: 10
                                                    color: Theme.primaryLight
                                                    anchors.verticalCenter: parent.verticalCenter
                                                }
                                            }

                                            MouseArea {
                                                id: seeAllMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: discoverBridge.openCatalog(modelData.targetPeriod)
                                            }
                                        }
                                    }
                                }

                                // Yatay Kart Şeridi
                                ListView {
                                    id: shelfList
                                    width: parent.width
                                    height: parent.shelfHeight
                                    orientation: ListView.Horizontal
                                    spacing: 16
                                    clip: true
                                    boundsBehavior: Flickable.StopAtBounds
                                    model: modelData.items

                                    Behavior on contentX { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }

                                    delegate: DiscoverMediaCard {
                                        width: shelfList.parent.shelfCardWidth
                                        itemData: modelData
                                        isLandscape: shelfList.parent.isGameShelf
                                        onCardClicked: function(item) { root.openPreview(item) }
                                        onQuickAdd: function(cat, title, rating) { root.handleQuickAdd(cat, title, rating) }
                                        onAddToPlan: function(cat, title) { discoverBridge.addToPlans(cat, title) }
                                        onHideRequested: function(cat, itemId, title) { discoverBridge.hideItem(cat, itemId, title) }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // ---------------- B. KATALOG & ARAMA MODU (Izgara) ----------------
            Item {
                anchors.fill: parent
                visible: discoverBridge.viewMode !== "showcase"

                BusyIndicator {
                    anchors.centerIn: parent
                    running: discoverBridge.isLoading
                    visible: discoverBridge.isLoading
                    z: 10
                }

                EmptyState {
                    anchors.centerIn: parent
                    visible: catalogModel.count === 0 && !discoverBridge.isLoading
                    icon: Icons.search
                    title: discoverBridge.missingKey !== "" ? (discoverBridge.missingKey + " Anahtarı Eksik") : "Sonuç Bulunamadı"
                    description: discoverBridge.missingKey !== ""
                        ? ("Bu kategori için " + discoverBridge.missingKey + " API anahtarı gerekiyor. Ayarlar sayfasındaki API Anahtarları bölümünden girebilirsiniz.")
                        : (discoverBridge.emptyHint !== ""
                            ? discoverBridge.emptyHint
                            : "Seçtiğiniz kriterlere uygun içerik bulunamadı. Filtreleri değiştirmeyi veya sıfırlamayı deneyin.")
                    actionText: discoverBridge.missingKey !== "" ? "Ayarları Aç" : (discoverBridge.activeFilterCount > 0 ? "Filtreleri Sıfırla" : "Yenile")
                    onActionClicked: {
                        if (discoverBridge.missingKey !== "") root.openSettingsRequested()
                        else if (discoverBridge.activeFilterCount > 0) discoverBridge.clearAllFilters()
                        else discoverBridge.refresh()
                    }
                }

                GridView {
                    id: discoverGrid
                    anchors.fill: parent
                    visible: catalogModel.count > 0 && !discoverBridge.isLoading
                    clip: true
                    readonly property bool isGame: discoverBridge.activeCategory === "Oyun"
                    readonly property int minCellWidth: isGame ? 296 : 208
                    readonly property int cardGap: 18
                    cellWidth: Math.floor(width / Math.max(1, Math.floor(width / minCellWidth)))
                    cellHeight: isGame
                        ? (Math.round((cellWidth - cardGap) * 9.0 / 16.0) + 116 + cardGap)
                        : (Math.round((cellWidth - cardGap) * 1.5) + 124 + cardGap)
                    model: catalogModel

                    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                    onAtYEndChanged: {
                        if (atYEnd && count > 0 && contentHeight > height && discoverBridge.hasMore && !discoverBridge.isLoadingMore && !discoverBridge.isLoading)
                            discoverBridge.loadMore()
                    }

                    footer: Item {
                        width: discoverGrid.width
                        height: discoverBridge.hasMore ? 68 : 12
                        visible: discoverBridge.hasMore

                        CustomButton {
                            anchors.centerIn: parent
                            text: "Daha Fazla Yükle"
                            icon: Icons.refresh
                            variant: "secondary"
                            busy: discoverBridge.isLoadingMore
                            onClicked: discoverBridge.loadMore()
                        }
                    }

                    delegate: Item {
                        width: discoverGrid.cellWidth
                        height: discoverGrid.cellHeight

                        DiscoverMediaCard {
                            width: parent.width - discoverGrid.cardGap
                            anchors.centerIn: parent
                            itemData: root.toCardObj(model)
                            isLandscape: discoverGrid.isGame
                            onCardClicked: function(item) { root.openPreview(item) }
                            onQuickAdd: function(cat, title, rating) { root.handleQuickAdd(cat, title, rating) }
                            onAddToPlan: function(cat, title) { discoverBridge.addToPlans(cat, title) }
                            onHideRequested: function(cat, itemId, title) { discoverBridge.hideItem(cat, itemId, title) }
                        }
                    }
                }
            }
        }
    }

    // Rastgele Öneri Modalı
    RandomPickModal {
        id: randomPickModal
        onPlanRequested: function(cat, title) { discoverBridge.addToPlans(cat, title) }
        onHideRequested: function(cat, itemId, title) { discoverBridge.hideItem(cat, itemId, title) }
        onAddRequested: function(cat, title, rat) { root.handleQuickAdd(cat, title, rat) }
        onDetailsRequested: function(item) { root.openPreview(item) }
    }

    // İçerik Önizleme Modalı
    MediaPreviewModal {
        id: previewModal
        onPlanRequested: function(cat, title) { discoverBridge.addToPlans(cat, title) }
        onHideRequested: function(cat, itemId, title) { discoverBridge.hideItem(cat, itemId, title) }
        onAddRequested: function(cat, title, rat) { root.handleQuickAdd(cat, title, rat) }
        onSimilarClicked: function(item) { root.openPreview(item) }
    }
}
