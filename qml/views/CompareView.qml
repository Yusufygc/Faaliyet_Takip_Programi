// qml/views/CompareView.qml
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"
import "../components"

Rectangle {
    id: root

    color: Theme.bgApp

    property string scopeA: "month"
    property string scopeB: "month"
    property var periodsA: []
    property var periodsB: []
    property int periodIndexA: -1
    property int periodIndexB: -1
    property string selectedCategory: ""

    readonly property color colorA: "#6378E8"
    readonly property color colorB: "#D69E4E"

    readonly property string labelA: (periodIndexA >= 0 && periodIndexA < periodsA.length) ? periodsA[periodIndexA] : "1. Dönem"
    readonly property string labelB: (periodIndexB >= 0 && periodIndexB < periodsB.length) ? periodsB[periodIndexB] : "2. Dönem"

    readonly property int diffCount: compareBridge.totalA - compareBridge.totalB
    readonly property string diffPctText: {
        if (compareBridge.totalB === 0) return compareBridge.totalA > 0 ? "Yeni" : "%0"
        var pct = Math.round(((compareBridge.totalA - compareBridge.totalB) / compareBridge.totalB) * 100)
        return (pct > 0 ? "+" : "") + "%" + pct
    }
    readonly property real ratingDiff: Math.round((compareBridge.avgRatingA - compareBridge.avgRatingB) * 10) / 10

    readonly property var visibleCategoryRows: {
        var rows = compareBridge.categoryRows || []
        if (!selectedCategory) return rows
        var filtered = []
        for (var i = 0; i < rows.length; i++) {
            if (rows[i].name === selectedCategory) filtered.push(rows[i])
        }
        return filtered
    }

    function refreshPeriodsA() {
        periodsA = compareBridge.getAvailablePeriods(scopeA)
        periodIndexA = periodsA.length > 0 ? 0 : -1
        periodComboA.currentIndex = periodIndexA
    }

    function refreshPeriodsB() {
        periodsB = compareBridge.getAvailablePeriods(scopeB)
        periodIndexB = periodsB.length > 1 ? 1 : (periodsB.length > 0 ? 0 : -1)
        periodComboB.currentIndex = periodIndexB
    }

    function doCompare() {
        if (periodIndexA >= 0 && periodIndexB >= 0) {
            compareBridge.compare(scopeA, periodsA[periodIndexA], scopeB, periodsB[periodIndexB])
            // Seçili kategori yeni karşılaştırmada yoksa filtreyi temizle
            if (selectedCategory !== "") {
                var found = false
                var rows = compareBridge.categoryRows || []
                for (var i = 0; i < rows.length; i++) {
                    if (rows[i].name === selectedCategory) { found = true; break }
                }
                if (!found) selectedCategory = ""
            }
        }
    }

    function swapPeriods() {
        var oldScopeA = scopeA
        var oldValA = (periodIndexA >= 0 && periodIndexA < periodsA.length) ? periodsA[periodIndexA] : ""
        var oldScopeB = scopeB
        var oldValB = (periodIndexB >= 0 && periodIndexB < periodsB.length) ? periodsB[periodIndexB] : ""

        scopeA = oldScopeB
        scopeB = oldScopeA
        periodsA = compareBridge.getAvailablePeriods(scopeA)
        periodsB = compareBridge.getAvailablePeriods(scopeB)
        periodIndexA = Math.max(0, periodsA.indexOf(oldValB))
        periodIndexB = Math.max(0, periodsB.indexOf(oldValA))
        scaleComboA.currentIndex = scopeA === "year" ? 1 : 0
        scaleComboB.currentIndex = scopeB === "year" ? 1 : 0
        periodComboA.currentIndex = periodIndexA
        periodComboB.currentIndex = periodIndexB
        doCompare()
    }

    Component.onCompleted: {
        refreshPeriodsA()
        refreshPeriodsB()
        doCompare()
    }

    ScrollView {
        anchors.fill: parent
        contentWidth: availableWidth
        clip: true

        Column {
            width: parent.width - 56
            anchors.horizontalCenter: parent.horizontalCenter
            topPadding: 28
            bottomPadding: 36
            spacing: 18

            // --- 1. Başlık ---
            Column {
                spacing: 4

                Text {
                    text: "Dönem Karşılaştırma"
                    font.pixelSize: Theme.fontTitle
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                }

                Text {
                    text: "İki dönemi adet, ortalama puan ve kategori dağılımı üzerinden doğrudan kıyaslayın"
                    font.pixelSize: Theme.fontSm
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                }
            }

            // --- 2. Birleşik Karşılaştırma Çubuğu (Dönem A ⇄ Dönem B) ---
            Rectangle {
                width: parent.width
                height: 58
                radius: Theme.radiusLg
                color: Theme.bgCard
                border.color: Theme.borderSubtle
                border.width: 1

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 16
                    anchors.rightMargin: 16
                    spacing: 12

                    // 1. Dönem
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        Rectangle {
                            width: 8
                            height: 8
                            radius: 4
                            color: root.colorA
                        }

                        Text {
                            text: "1. Dönem"
                            font.pixelSize: Theme.fontSm
                            font.weight: Font.DemiBold
                            font.family: Theme.fontFamily
                            color: Theme.textSecondary
                        }

                        CustomComboBox {
                            id: scaleComboA
                            Layout.preferredWidth: 96
                            implicitHeight: 36
                            model: ["Aylık", "Yıllık"]
                            currentIndex: root.scopeA === "year" ? 1 : 0
                            onActivated: {
                                root.scopeA = currentIndex === 1 ? "year" : "month"
                                root.refreshPeriodsA()
                                root.doCompare()
                            }
                            Connections {
                                target: root
                                function onScopeAChanged() { scaleComboA.currentIndex = root.scopeA === "year" ? 1 : 0 }
                            }
                        }

                        CustomComboBox {
                            id: periodComboA
                            Layout.fillWidth: true
                            implicitHeight: 36
                            model: root.periodsA
                            currentIndex: root.periodIndexA
                            onActivated: {
                                root.periodIndexA = currentIndex
                                root.doCompare()
                            }
                            Connections {
                                target: root
                                function onPeriodIndexAChanged() { periodComboA.currentIndex = root.periodIndexA }
                            }
                        }
                    }

                    // Yer Değiştir (⇄) Butonu
                    Rectangle {
                        Layout.preferredWidth: 36
                        Layout.preferredHeight: 36
                        radius: Theme.radiusMd
                        color: swapHover.containsMouse ? Theme.bgCardElevated : Theme.bgInput
                        border.color: swapHover.containsMouse ? Theme.borderLight : Theme.borderSubtle
                        border.width: 1

                        Icon {
                            name: Icons.swap
                            size: 13
                            color: swapHover.containsMouse ? Theme.primaryLight : Theme.textSecondary
                            anchors.centerIn: parent
                        }

                        MouseArea {
                            id: swapHover
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            ToolTip.visible: containsMouse
                            ToolTip.text: "Dönemleri yer değiştir"
                            ToolTip.delay: 300
                            onClicked: root.swapPeriods()
                        }
                    }

                    // 2. Dönem
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        Rectangle {
                            width: 8
                            height: 8
                            radius: 4
                            color: root.colorB
                        }

                        Text {
                            text: "2. Dönem"
                            font.pixelSize: Theme.fontSm
                            font.weight: Font.DemiBold
                            font.family: Theme.fontFamily
                            color: Theme.textSecondary
                        }

                        CustomComboBox {
                            id: scaleComboB
                            Layout.preferredWidth: 96
                            implicitHeight: 36
                            model: ["Aylık", "Yıllık"]
                            currentIndex: root.scopeB === "year" ? 1 : 0
                            onActivated: {
                                root.scopeB = currentIndex === 1 ? "year" : "month"
                                root.refreshPeriodsB()
                                root.doCompare()
                            }
                            Connections {
                                target: root
                                function onScopeBChanged() { scaleComboB.currentIndex = root.scopeB === "year" ? 1 : 0 }
                            }
                        }

                        CustomComboBox {
                            id: periodComboB
                            Layout.fillWidth: true
                            implicitHeight: 36
                            model: root.periodsB
                            currentIndex: root.periodIndexB
                            onActivated: {
                                root.periodIndexB = currentIndex
                                root.doCompare()
                            }
                            Connections {
                                target: root
                                function onPeriodIndexBChanged() { periodComboB.currentIndex = root.periodIndexB }
                            }
                        }
                    }
                }
            }

            // --- 3. Üç Kompakt Delta KPI Kartı ---
            RowLayout {
                width: parent.width
                spacing: 14

                // KPI 1: Toplam Faaliyet
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 98
                    radius: Theme.radiusLg
                    color: Theme.bgCard
                    border.color: Theme.borderSubtle
                    border.width: 1

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 16
                        spacing: 8

                        RowLayout {
                            Layout.fillWidth: true

                            Text {
                                text: "Toplam Faaliyet"
                                font.pixelSize: Theme.fontXs + 1
                                font.weight: Font.Medium
                                font.family: Theme.fontFamily
                                color: Theme.textSecondary
                            }

                            Item { Layout.fillWidth: true }

                            Badge {
                                text: root.diffCount === 0
                                    ? "Eşit"
                                    : ((root.diffCount > 0 ? "+" : "") + root.diffCount + " · " + root.diffPctText)
                                badgeColor: root.diffCount > 0 ? Theme.success : (root.diffCount < 0 ? Theme.danger : Theme.textSecondary)
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 10

                            Text {
                                text: String(compareBridge.totalA)
                                font.pixelSize: 26
                                font.weight: Font.DemiBold
                                font.family: Theme.fontFamily
                                color: Theme.readableOn(root.colorA)
                            }

                            Text {
                                text: "vs"
                                font.pixelSize: Theme.fontXs + 1
                                font.family: Theme.fontFamily
                                color: Theme.textMuted
                            }

                            Text {
                                text: String(compareBridge.totalB)
                                font.pixelSize: 20
                                font.weight: Font.Medium
                                font.family: Theme.fontFamily
                                color: Theme.readableOn(root.colorB)
                            }

                            Item { Layout.fillWidth: true }
                        }
                    }
                }

                // KPI 2: Ortalama Puan
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 98
                    radius: Theme.radiusLg
                    color: Theme.bgCard
                    border.color: Theme.borderSubtle
                    border.width: 1

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 16
                        spacing: 8

                        RowLayout {
                            Layout.fillWidth: true

                            Text {
                                text: "Ortalama Puan"
                                font.pixelSize: Theme.fontXs + 1
                                font.weight: Font.Medium
                                font.family: Theme.fontFamily
                                color: Theme.textSecondary
                            }

                            Item { Layout.fillWidth: true }

                            Badge {
                                visible: compareBridge.avgRatingA > 0 && compareBridge.avgRatingB > 0
                                text: root.ratingDiff === 0
                                    ? "Eşit"
                                    : ((root.ratingDiff > 0 ? "+" : "") + root.ratingDiff.toFixed(1))
                                badgeColor: root.ratingDiff > 0 ? Theme.success : (root.ratingDiff < 0 ? Theme.danger : Theme.textSecondary)
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 10

                            Text {
                                text: compareBridge.avgRatingA > 0 ? compareBridge.avgRatingA.toFixed(1) : "-"
                                font.pixelSize: 26
                                font.weight: Font.DemiBold
                                font.family: Theme.fontFamily
                                color: Theme.readableOn(root.colorA)
                            }

                            Text {
                                text: "vs"
                                font.pixelSize: Theme.fontXs + 1
                                font.family: Theme.fontFamily
                                color: Theme.textMuted
                            }

                            Text {
                                text: compareBridge.avgRatingB > 0 ? compareBridge.avgRatingB.toFixed(1) : "-"
                                font.pixelSize: 20
                                font.weight: Font.Medium
                                font.family: Theme.fontFamily
                                color: Theme.readableOn(root.colorB)
                            }

                            Item { Layout.fillWidth: true }
                        }
                    }
                }

                // KPI 3: Lider Kategori
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 98
                    radius: Theme.radiusLg
                    color: Theme.bgCard
                    border.color: Theme.borderSubtle
                    border.width: 1

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 16
                        spacing: 8

                        Text {
                            text: "Lider Kategori"
                            font.pixelSize: Theme.fontXs + 1
                            font.weight: Font.Medium
                            font.family: Theme.fontFamily
                            color: Theme.textSecondary
                        }

                        Column {
                            spacing: 4
                            Layout.fillWidth: true

                            Row {
                                spacing: 7
                                Rectangle {
                                    width: 7
                                    height: 7
                                    radius: 3.5
                                    color: root.colorA
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                                Text {
                                    text: compareBridge.topCategoryCountA > 0
                                        ? (compareBridge.topCategoryA + " (" + compareBridge.topCategoryCountA + ")")
                                        : "-"
                                    font.pixelSize: Theme.fontSm + 1
                                    font.weight: Font.DemiBold
                                    font.family: Theme.fontFamily
                                    color: Theme.textPrimary
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                            }

                            Row {
                                spacing: 7
                                Rectangle {
                                    width: 7
                                    height: 7
                                    radius: 3.5
                                    color: root.colorB
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                                Text {
                                    text: compareBridge.topCategoryCountB > 0
                                        ? (compareBridge.topCategoryB + " (" + compareBridge.topCategoryCountB + ")")
                                        : "-"
                                    font.pixelSize: Theme.fontSm
                                    font.family: Theme.fontFamily
                                    color: Theme.textSecondary
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                            }
                        }
                    }
                }
            }

            // --- 4. Butterfly (Kelebek) Kategori Karşılaştırma Grafiği ---
            Rectangle {
                width: parent.width
                implicitHeight: chartCardCol.implicitHeight + 36
                radius: Theme.radiusLg
                color: Theme.bgCard
                border.color: Theme.borderSubtle
                border.width: 1

                Column {
                    id: chartCardCol
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 14

                    RowLayout {
                        width: parent.width
                        spacing: 10

                        Text {
                            text: "Kategori Bazlı Dağılım"
                            font.pixelSize: Theme.fontLg - 1
                            font.weight: Font.DemiBold
                            font.family: Theme.fontFamily
                            color: Theme.textPrimary
                        }

                        Text {
                            text: "Filtrelemek için bir kategoriye tıklayın"
                            font.pixelSize: Theme.fontXs
                            font.family: Theme.fontFamily
                            color: Theme.textMuted
                        }

                        Item { Layout.fillWidth: true }

                        CustomButton {
                            visible: root.selectedCategory !== ""
                            text: "Tümünü Göster"
                            variant: "ghost"
                            fontSize: Theme.fontXs
                            implicitHeight: 28
                            onClicked: root.selectedCategory = ""
                        }
                    }

                    CompareButterflyChart {
                        width: parent.width
                        visible: (compareBridge.categoryRows || []).length > 0
                        categoryRows: compareBridge.categoryRows
                        maxCount: compareBridge.maxCategoryCount
                        periodALabel: root.labelA
                        periodBLabel: root.labelB
                        selectedCategory: root.selectedCategory
                        colorA: root.colorA
                        colorB: root.colorB
                        onCategorySelected: function(cat) {
                            root.selectedCategory = (root.selectedCategory === cat) ? "" : cat
                        }
                    }

                    EmptyState {
                        width: parent.width
                        height: 150
                        visible: (compareBridge.categoryRows || []).length === 0
                        icon: Icons.nav_compare
                        title: "Karşılaştırılacak Kayıt Yok"
                        description: "Seçili dönemlerde henüz faaliyet kaydı bulunmuyor."
                    }
                }
            }

            // --- 5. Hizalı Kategori Detay Matrisi ---
            Rectangle {
                width: parent.width
                visible: root.visibleCategoryRows.length > 0
                implicitHeight: detailCol.implicitHeight + 36
                radius: Theme.radiusLg
                color: Theme.bgCard
                border.color: Theme.borderSubtle
                border.width: 1

                Column {
                    id: detailCol
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 14

                    RowLayout {
                        width: parent.width

                        Text {
                            text: "Dönem Kayıtları"
                            font.pixelSize: Theme.fontLg - 1
                            font.weight: Font.DemiBold
                            font.family: Theme.fontFamily
                            color: Theme.textPrimary
                        }

                        Item { Layout.fillWidth: true }

                        Badge {
                            text: root.selectedCategory !== "" ? root.selectedCategory : "Tüm Kategoriler"
                            badgeColor: root.selectedCategory !== "" ? Theme.categoryColor(root.selectedCategory) : Theme.textSecondary
                        }
                    }

                    Repeater {
                        model: root.visibleCategoryRows

                        Column {
                            id: catRowCol
                            width: detailCol.width
                            spacing: 10
                            property bool expandedA: false
                            property bool expandedB: false
                            readonly property int initialChipLimit: 24

                            Rectangle {
                                width: parent.width
                                height: 1
                                color: Theme.borderSubtle
                            }

                            // Kategori başlık satırı
                            RowLayout {
                                width: parent.width
                                spacing: 10

                                Rectangle {
                                    width: 7
                                    height: 7
                                    radius: 3.5
                                    color: modelData.color
                                }

                                Text {
                                    text: modelData.name
                                    font.pixelSize: Theme.fontSm + 1
                                    font.weight: Font.DemiBold
                                    font.family: Theme.fontFamily
                                    color: Theme.textPrimary
                                }

                                Text {
                                    text: root.labelA + ": " + modelData.countA + "  ·  " + root.labelB + ": " + modelData.countB
                                    font.pixelSize: Theme.fontXs
                                    font.family: Theme.fontFamily
                                    color: Theme.textMuted
                                }

                                Item { Layout.fillWidth: true }

                                Badge {
                                    text: modelData.delta > 0 ? ("+" + modelData.delta) : (modelData.delta < 0 ? String(modelData.delta) : "Eşit")
                                    badgeColor: modelData.delta > 0 ? Theme.success : (modelData.delta < 0 ? Theme.danger : Theme.textSecondary)
                                }
                            }

                            // Sol (1. Dönem) | Hairline | Sağ (2. Dönem)
                            RowLayout {
                                width: parent.width
                                spacing: 16

                                // Sol sütun: 1. Dönem
                                Item {
                                    Layout.fillWidth: true
                                    Layout.alignment: Qt.AlignTop
                                    implicitHeight: Math.max(28, flowA.implicitHeight)

                                    Flow {
                                        id: flowA
                                        width: parent.width
                                        spacing: 6
                                        visible: modelData.itemsA.length > 0

                                        Repeater {
                                            model: catRowCol.expandedA
                                                ? (modelData.itemsA || [])
                                                : (modelData.itemsA || []).slice(0, catRowCol.initialChipLimit)

                                            Rectangle {
                                                height: 28
                                                width: Math.min(chipARow.implicitWidth + 18, flowA.width)
                                                radius: Theme.radiusSm
                                                color: Theme.bgInput
                                                border.color: Theme.borderSubtle
                                                border.width: 1

                                                Row {
                                                    id: chipARow
                                                    anchors.centerIn: parent
                                                    spacing: 6

                                                    Text {
                                                        text: modelData.name
                                                        font.pixelSize: Theme.fontXs + 1
                                                        font.family: Theme.fontFamily
                                                        color: Theme.textPrimary
                                                        elide: Text.ElideRight
                                                        width: Math.min(implicitWidth, flowA.width - (modelData.rating > 0 ? 60 : 20))
                                                        anchors.verticalCenter: parent.verticalCenter
                                                    }

                                                    Row {
                                                        visible: modelData.rating > 0
                                                        spacing: 3
                                                        anchors.verticalCenter: parent.verticalCenter

                                                        Icon {
                                                            name: Icons.star
                                                            size: 9
                                                            color: Theme.warning
                                                            anchors.verticalCenter: parent.verticalCenter
                                                        }

                                                        Text {
                                                            text: modelData.rating % 1 === 0 ? String(Math.round(modelData.rating)) : modelData.rating.toFixed(1)
                                                            font.pixelSize: Theme.fontXs
                                                            font.weight: Font.DemiBold
                                                            font.family: Theme.fontFamily
                                                            color: Theme.warningText
                                                            anchors.verticalCenter: parent.verticalCenter
                                                        }
                                                    }
                                                }
                                            }
                                        }

                                        Rectangle {
                                            visible: (modelData.itemsA || []).length > catRowCol.initialChipLimit
                                            height: 28
                                            width: moreAText.implicitWidth + 18
                                            radius: Theme.radiusSm
                                            color: moreAMouse.containsMouse ? Theme.bgCardHover : "transparent"
                                            border.color: Theme.borderLight
                                            border.width: 1

                                            Text {
                                                id: moreAText
                                                anchors.centerIn: parent
                                                text: catRowCol.expandedA
                                                    ? "Daha az göster"
                                                    : ("+" + ((modelData.itemsA || []).length - catRowCol.initialChipLimit) + " daha göster")
                                                font.pixelSize: Theme.fontXs
                                                font.weight: Font.Medium
                                                font.family: Theme.fontFamily
                                                color: Theme.accentText
                                            }

                                            MouseArea {
                                                id: moreAMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: catRowCol.expandedA = !catRowCol.expandedA
                                            }
                                        }
                                    }

                                    Text {
                                        visible: (modelData.itemsA || []).length === 0
                                        text: "Kayıt yok"
                                        font.pixelSize: Theme.fontXs + 1
                                        font.family: Theme.fontFamily
                                        color: Theme.textMuted
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }

                                // Dikey ayırıcı
                                Rectangle {
                                    Layout.preferredWidth: 1
                                    Layout.fillHeight: true
                                    Layout.minimumHeight: 28
                                    color: Theme.borderSubtle
                                }

                                // Sağ sütun: 2. Dönem
                                Item {
                                    Layout.fillWidth: true
                                    Layout.alignment: Qt.AlignTop
                                    implicitHeight: Math.max(28, flowB.implicitHeight)

                                    Flow {
                                        id: flowB
                                        width: parent.width
                                        spacing: 6
                                        visible: modelData.itemsB.length > 0

                                        Repeater {
                                            model: catRowCol.expandedB
                                                ? (modelData.itemsB || [])
                                                : (modelData.itemsB || []).slice(0, catRowCol.initialChipLimit)

                                            Rectangle {
                                                height: 28
                                                width: Math.min(chipBRow.implicitWidth + 18, flowB.width)
                                                radius: Theme.radiusSm
                                                color: Theme.bgInput
                                                border.color: Theme.borderSubtle
                                                border.width: 1

                                                Row {
                                                    id: chipBRow
                                                    anchors.centerIn: parent
                                                    spacing: 6

                                                    Text {
                                                        text: modelData.name
                                                        font.pixelSize: Theme.fontXs + 1
                                                        font.family: Theme.fontFamily
                                                        color: Theme.textPrimary
                                                        elide: Text.ElideRight
                                                        width: Math.min(implicitWidth, flowB.width - (modelData.rating > 0 ? 60 : 20))
                                                        anchors.verticalCenter: parent.verticalCenter
                                                    }

                                                    Row {
                                                        visible: modelData.rating > 0
                                                        spacing: 3
                                                        anchors.verticalCenter: parent.verticalCenter

                                                        Icon {
                                                            name: Icons.star
                                                            size: 9
                                                            color: Theme.warning
                                                            anchors.verticalCenter: parent.verticalCenter
                                                        }

                                                        Text {
                                                            text: modelData.rating % 1 === 0 ? String(Math.round(modelData.rating)) : modelData.rating.toFixed(1)
                                                            font.pixelSize: Theme.fontXs
                                                            font.weight: Font.DemiBold
                                                            font.family: Theme.fontFamily
                                                            color: Theme.warningText
                                                            anchors.verticalCenter: parent.verticalCenter
                                                        }
                                                    }
                                                }
                                            }
                                        }

                                        Rectangle {
                                            visible: (modelData.itemsB || []).length > catRowCol.initialChipLimit
                                            height: 28
                                            width: moreBText.implicitWidth + 18
                                            radius: Theme.radiusSm
                                            color: moreBMouse.containsMouse ? Theme.bgCardHover : "transparent"
                                            border.color: Theme.borderLight
                                            border.width: 1

                                            Text {
                                                id: moreBText
                                                anchors.centerIn: parent
                                                text: catRowCol.expandedB
                                                    ? "Daha az göster"
                                                    : ("+" + ((modelData.itemsB || []).length - catRowCol.initialChipLimit) + " daha göster")
                                                font.pixelSize: Theme.fontXs
                                                font.weight: Font.Medium
                                                font.family: Theme.fontFamily
                                                color: Theme.accentText
                                            }

                                            MouseArea {
                                                id: moreBMouse
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: catRowCol.expandedB = !catRowCol.expandedB
                                            }
                                        }
                                    }

                                    Text {
                                        visible: (modelData.itemsB || []).length === 0
                                        text: "Kayıt yok"
                                        font.pixelSize: Theme.fontXs + 1
                                        font.family: Theme.fontFamily
                                        color: Theme.textMuted
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
