// qml/views/StatsView.qml
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"
import "../components"
import "../modals"

Rectangle {
    id: root

    color: Theme.bgApp

    property string filterMode: "monthly"   // "monthly" | "yearly" | "all"
    property int selectedYear: new Date().getFullYear()
    property int selectedMonth: new Date().getMonth() + 1
    readonly property int currentYear: new Date().getFullYear()
    readonly property int currentMonth: new Date().getMonth() + 1
    readonly property var monthNamesFull: [
        "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
        "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"
    ]
    readonly property bool isCurrentPeriod: filterMode === "monthly"
        ? (selectedYear === currentYear && selectedMonth === currentMonth)
        : (filterMode === "yearly" ? selectedYear === currentYear : true)

    function applyPeriodFilter() {
        if (filterMode === "all") {
            statsBridge.loadStats("", false, true)
        } else if (filterMode === "yearly") {
            statsBridge.loadStats(String(selectedYear), true, false)
        } else {
            var mm = String(selectedMonth).padStart(2, '0')
            statsBridge.loadStats(selectedYear + "-" + mm, false, false)
        }
    }

    function stepPeriod(delta) {
        if (filterMode === "yearly") {
            selectedYear += delta
        } else if (filterMode === "monthly") {
            var m = selectedMonth + delta
            if (m < 1) {
                selectedMonth = 12
                selectedYear -= 1
            } else if (m > 12) {
                selectedMonth = 1
                selectedYear += 1
            } else {
                selectedMonth = m
            }
        }
        applyPeriodFilter()
    }

    function jumpToToday() {
        selectedYear = currentYear
        selectedMonth = currentMonth
        applyPeriodFilter()
    }

    Component.onCompleted: {
        applyPeriodFilter()
        statsBridge.loadTrend(selectedYear, "Hepsi")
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
            spacing: 24

            // --- 1. Başlık & Aksiyon Alanı ---
            Item {
                width: parent.width
                height: 44

                Column {
                    anchors.left: parent.left
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 4

                    Text {
                        text: "İstatistik & Trend Paneli"
                        font.pixelSize: Theme.fontTitle
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.textPrimary
                    }

                    Text {
                        text: "Aktivite dağılımlarınız, pasta grafiği, puan ortalamalarınız ve zaman serisi trendleri"
                        font.pixelSize: Theme.fontSm
                        font.family: Theme.fontFamily
                        color: Theme.textSecondary
                    }
                }

                // PDF Rapor Butonu
                CustomButton {
                    text: "PDF Raporu Oluştur"
                    icon: Icons.pdf
                    variant: "secondary"
                    fontSize: Theme.fontSm
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    busy: statsBridge.isExportingPdf
                    onClicked: {
                        pdfExportModal.openExport(
                            statsBridge.datePrefix,
                            statsBridge.isYearOnly,
                            statsBridge.isAllTime
                        )
                    }
                }
            }

            // --- 2. Dönem Filtre Çubuğu (Segmented + Ay/Yıl Stepper) ---
            Rectangle {
                width: parent.width
                height: 54
                radius: Theme.radiusLg
                color: Theme.bgCard
                border.color: Theme.borderSubtle
                border.width: 1

                Item {
                    anchors.fill: parent
                    anchors.leftMargin: 12
                    anchors.rightMargin: 12

                    Row {
                        anchors.left: parent.left
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 12

                        // Sol: 3'lü Mod Seçici (Aylık | Yıllık | Tüm Zamanlar)
                        Rectangle {
                            height: 36
                            implicitWidth: modeSegRow.implicitWidth + 6
                            radius: Theme.radiusMd
                            color: Theme.bgInput
                            border.color: Theme.borderSubtle
                            border.width: 1
                            anchors.verticalCenter: parent.verticalCenter

                            Row {
                                id: modeSegRow
                                anchors.centerIn: parent
                                spacing: 2

                                Repeater {
                                    model: [
                                        { "key": "monthly", "label": "Aylık" },
                                        { "key": "yearly",  "label": "Yıllık" },
                                        { "key": "all",     "label": "Tüm Zamanlar" }
                                    ]

                                    Rectangle {
                                        readonly property bool active: root.filterMode === modelData.key
                                        height: 30
                                        implicitWidth: mTxt.implicitWidth + 22
                                        radius: Theme.radiusSm
                                        color: active ? Theme.bgCardElevated : (mMouse.containsMouse ? Qt.rgba(Theme.bgCardElevated.r, Theme.bgCardElevated.g, Theme.bgCardElevated.b, 0.45) : "transparent")
                                        border.color: active ? Theme.borderLight : "transparent"
                                        border.width: active ? 1 : 0

                                        Behavior on color { ColorAnimation { duration: Theme.animFast } }

                                        Text {
                                            id: mTxt
                                            anchors.centerIn: parent
                                            text: modelData.label
                                            font.pixelSize: Theme.fontSm
                                            font.weight: parent.active ? Font.DemiBold : Font.Normal
                                            font.family: Theme.fontFamily
                                            color: parent.active ? Theme.textPrimary : Theme.textSecondary
                                        }

                                        MouseArea {
                                            id: mMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: {
                                                if (root.filterMode !== modelData.key) {
                                                    root.filterMode = modelData.key
                                                    root.applyPeriodFilter()
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }

                        // İnce dikey ayırıcı
                        Rectangle {
                            width: 1
                            height: 22
                            color: Theme.borderSubtle
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        // Orta (Aylık): ◀ [Ay] [Yıl] ▶ + Bu Ay
                        Row {
                            visible: root.filterMode === "monthly"
                            spacing: 6
                            anchors.verticalCenter: parent.verticalCenter

                            IconButton {
                                size: 34
                                iconSize: 11
                                icon: Icons.chevron_left
                                tip: "Önceki ay"
                                onClicked: root.stepPeriod(-1)
                            }

                            CustomComboBox {
                                id: monthCombo
                                width: 122
                                height: 34
                                model: root.monthNamesFull
                                currentIndex: root.selectedMonth - 1
                                onActivated: {
                                    root.selectedMonth = currentIndex + 1
                                    root.applyPeriodFilter()
                                }
                            }

                            CustomComboBox {
                                id: yearCombo
                                width: 88
                                height: 34
                                model: statsBridge.availableYears
                                currentIndex: Math.max(0, statsBridge.availableYears.indexOf(String(root.selectedYear)))
                                onActivated: {
                                    var y = parseInt(currentText, 10)
                                    if (!isNaN(y)) {
                                        root.selectedYear = y
                                        root.applyPeriodFilter()
                                    }
                                }
                            }

                            IconButton {
                                size: 34
                                iconSize: 11
                                icon: Icons.chevron_right
                                tip: "Sonraki ay"
                                onClicked: root.stepPeriod(1)
                            }

                            Rectangle {
                                visible: !root.isCurrentPeriod
                                height: 30
                                implicitWidth: todayMonthTxt.implicitWidth + 18
                                radius: 15
                                color: todayMonthMouse.containsMouse ? Theme.primaryGlow : "transparent"
                                border.color: todayMonthMouse.containsMouse ? Theme.primary : Theme.borderSubtle
                                border.width: 1
                                anchors.verticalCenter: parent.verticalCenter

                                Text {
                                    id: todayMonthTxt
                                    anchors.centerIn: parent
                                    text: "Bu Ay"
                                    font.pixelSize: Theme.fontXs
                                    font.weight: Font.Medium
                                    font.family: Theme.fontFamily
                                    color: todayMonthMouse.containsMouse ? Theme.primaryLight : Theme.textSecondary
                                }

                                MouseArea {
                                    id: todayMonthMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.jumpToToday()
                                }
                            }
                        }

                        // Orta (Yıllık): ◀ [Yıl] ▶ + Bu Yıl
                        Row {
                            visible: root.filterMode === "yearly"
                            spacing: 6
                            anchors.verticalCenter: parent.verticalCenter

                            IconButton {
                                size: 34
                                iconSize: 11
                                icon: Icons.chevron_left
                                tip: "Önceki yıl"
                                onClicked: root.stepPeriod(-1)
                            }

                            CustomComboBox {
                                id: yearOnlyCombo
                                width: 96
                                height: 34
                                model: statsBridge.availableYears
                                currentIndex: Math.max(0, statsBridge.availableYears.indexOf(String(root.selectedYear)))
                                onActivated: {
                                    var y = parseInt(currentText, 10)
                                    if (!isNaN(y)) {
                                        root.selectedYear = y
                                        root.applyPeriodFilter()
                                    }
                                }
                            }

                            IconButton {
                                size: 34
                                iconSize: 11
                                icon: Icons.chevron_right
                                tip: "Sonraki yıl"
                                onClicked: root.stepPeriod(1)
                            }

                            Rectangle {
                                visible: !root.isCurrentPeriod
                                height: 30
                                implicitWidth: todayYearTxt.implicitWidth + 18
                                radius: 15
                                color: todayYearMouse.containsMouse ? Theme.primaryGlow : "transparent"
                                border.color: todayYearMouse.containsMouse ? Theme.primary : Theme.borderSubtle
                                border.width: 1
                                anchors.verticalCenter: parent.verticalCenter

                                Text {
                                    id: todayYearTxt
                                    anchors.centerIn: parent
                                    text: "Bu Yıl"
                                    font.pixelSize: Theme.fontXs
                                    font.weight: Font.Medium
                                    font.family: Theme.fontFamily
                                    color: todayYearMouse.containsMouse ? Theme.primaryLight : Theme.textSecondary
                                }

                                MouseArea {
                                    id: todayYearMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.jumpToToday()
                                }
                            }
                        }

                        // Orta (Tüm Zamanlar): Bilgi etiketi
                        Row {
                            visible: root.filterMode === "all"
                            spacing: 8
                            anchors.verticalCenter: parent.verticalCenter

                            Icon {
                                name: Icons.calendar
                                size: 13
                                color: Theme.textMuted
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            Text {
                                text: "Tüm kayıtlı dönemler analiz ediliyor"
                                font.pixelSize: Theme.fontSm
                                font.family: Theme.fontFamily
                                color: Theme.textSecondary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }
                    }

                    // Sağ: Kompakt Yenile İkon Butonu
                    IconButton {
                        anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter
                        size: 34
                        iconSize: 13
                        icon: Icons.refresh
                        tip: "İstatistikleri yenile"
                        onClicked: root.applyPeriodFilter()
                    }
                }
            }

            // --- 3. KPI Özet Kartları (Vektör İkon Rozetleri) ---
            Row {
                width: parent.width
                spacing: 16

                StatCard {
                    width: (parent.width - 32) / 3
                    height: 112
                    title: "Toplam Faaliyet"
                    value: String(statsBridge.kpiTotal)
                    subtitle: statsBridge.isAllTime ? "Tüm zamanlar toplamı" : (statsBridge.isYearOnly ? "Yıllık toplam aktivite" : "Aylık toplam aktivite")
                    icon: Icons.nav_list
                    accentColor: Theme.primary
                }

                StatCard {
                    width: (parent.width - 32) / 3
                    height: 112
                    title: "Genel Ortalama Puan"
                    value: statsBridge.kpiAvgRating > 0 ? statsBridge.kpiAvgRating.toFixed(1) + " / 10" : "-"
                    subtitle: "Değerlendirilen faaliyetler üzerinden"
                    icon: Icons.star
                    accentColor: Theme.warning
                }

                StatCard {
                    width: (parent.width - 32) / 3
                    height: 112
                    title: "En Aktif Kategori"
                    value: statsBridge.kpiTopCategory
                    subtitle: statsBridge.kpiTopCategoryCount > 0 ? (statsBridge.kpiTopCategoryCount + " faaliyet ile lider") : "Veri bulunmuyor"
                    icon: Icons.trophy
                    accentColor: Theme.categoryColor(statsBridge.kpiTopCategory)
                }
            }

            // --- 4. BÖLÜM: Kategori Dağılımı & Pasta/Donut Grafiği ---
            Rectangle {
                width: parent.width
                implicitHeight: pieSectionCol.implicitHeight + 40
                radius: Theme.radiusLg
                color: Theme.bgCard
                border.color: Theme.borderSubtle
                border.width: 1

                Column {
                    id: pieSectionCol
                    anchors.fill: parent
                    anchors.margins: 20
                    spacing: 16

                    Item {
                        width: parent.width
                        height: 28

                        Row {
                            anchors.left: parent.left
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 8

                            Icon {
                                name: Icons.app_logo
                                size: 16
                                color: Theme.primary
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            Text {
                                text: "Kategori Dağılımı (Pasta & Detay)"
                                font.pixelSize: Theme.fontLg
                                font.bold: true
                                font.family: Theme.fontFamily
                                color: Theme.textPrimary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        Text {
                            text: "Detayları görmek için pasta dilimine veya kategoriye tıklayın"
                            font.pixelSize: Theme.fontXs
                            font.family: Theme.fontFamily
                            color: Theme.textMuted
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    // Pasta Grafiği ve Liste Tablosu — kutucuğun içinde ortalanmış kompakt blok
                    Row {
                        anchors.horizontalCenter: parent.horizontalCenter
                        spacing: 24

                        // Sol: İnteraktif Pasta/Donut Grafiği
                        CategoryPieChart {
                            id: pieChart
                            width: 280
                            height: 280
                            dataModel: statsBridge.categoryDistribution
                            totalCount: statsBridge.kpiTotal
                            onCategoryClicked: function(catName) {
                                categoryDetailModal.openCategory(catName)
                            }
                        }

                        // Sağ: Kategori Dağılım Listesi
                        ListView {
                            id: catListView
                            width: 390
                            implicitHeight: Math.max(260, contentHeight)
                            clip: true
                            model: statsBridge.categoryDistribution
                            spacing: 6

                            delegate: Rectangle {
                                id: catItem
                                width: catListView.width
                                height: 44
                                radius: Theme.radiusMd
                                color: catMouse.containsMouse ? Theme.bgCardElevated : Theme.bgInput
                                border.color: catMouse.containsMouse ? Theme.borderLight : Theme.borderSubtle
                                border.width: 1

                                Behavior on color { ColorAnimation { duration: Theme.animFast } }

                                Item {
                                    anchors.fill: parent
                                    anchors.leftMargin: 14
                                    anchors.rightMargin: 14

                                    Row {
                                        anchors.left: parent.left
                                        anchors.verticalCenter: parent.verticalCenter
                                        spacing: 10

                                        Badge {
                                            text: modelData.type
                                            badgeColor: modelData.color
                                            dotColor: modelData.color
                                            anchors.verticalCenter: parent.verticalCenter
                                        }

                                        Text {
                                            text: modelData.count + " Adet"
                                            font.pixelSize: Theme.fontSm
                                            font.weight: Font.DemiBold
                                            font.family: Theme.fontFamily
                                            color: Theme.textPrimary
                                            anchors.verticalCenter: parent.verticalCenter
                                        }
                                    }

                                    Row {
                                        anchors.right: parent.right
                                        anchors.verticalCenter: parent.verticalCenter
                                        spacing: 10

                                        // İlerleme Yüzde Barı (daha dengeli genişlik)
                                        Rectangle {
                                            width: 120
                                            height: 5
                                            radius: 2.5
                                            color: Theme.borderSubtle
                                            anchors.verticalCenter: parent.verticalCenter

                                            Rectangle {
                                                width: Math.max(4, parent.width * (modelData.percent / 100))
                                                height: parent.height
                                                radius: 2.5
                                                color: modelData.color
                                            }
                                        }

                                        Row {
                                            width: 44
                                            spacing: 3
                                            anchors.verticalCenter: parent.verticalCenter

                                            Text {
                                                text: modelData.avgRating > 0 ? modelData.avgRating.toFixed(1) : "-"
                                                font.pixelSize: Theme.fontXs
                                                font.weight: Font.DemiBold
                                                font.family: Theme.fontFamily
                                                color: Theme.textSecondary
                                                anchors.verticalCenter: parent.verticalCenter
                                            }

                                            Icon {
                                                name: Icons.star
                                                size: 9
                                                color: Theme.warning
                                                visible: modelData.avgRating > 0
                                                anchors.verticalCenter: parent.verticalCenter
                                            }
                                        }
                                    }
                                }

                                MouseArea {
                                    id: catMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: categoryDetailModal.openCategory(modelData.type)
                                }
                            }
                        }
                    }

                    Rectangle {
                        width: parent.width
                        height: 1
                        color: Theme.borderSubtle
                    }

                    // Alt: Kategori × Ay Yoğunluk Haritası (Tam Genişlik)
                    Column {
                        width: parent.width
                        spacing: 12

                        Text {
                            text: "Kategori × Ay Yoğunluk Haritası"
                            font.pixelSize: Theme.fontMd
                            font.bold: true
                            font.family: Theme.fontFamily
                            color: Theme.textPrimary
                        }

                        CategoryMonthHeatmap {
                            width: parent.width
                            dataModel: statsBridge.monthlyCategoryDistribution
                        }
                    }
                }
            }

            // --- 5. BÖLÜM: Zaman Serisi ve Trend Analizi ---
            Rectangle {
                width: parent.width
                implicitHeight: trendCol.implicitHeight + 40
                radius: Theme.radiusLg
                color: Theme.bgCard
                border.color: Theme.borderSubtle
                border.width: 1

                Column {
                    id: trendCol
                    anchors.fill: parent
                    anchors.margins: 20
                    spacing: 16

                    // Başlık ve Filtreler (Vektör İkonlu)
                    Item {
                        width: parent.width
                        height: 38

                        Row {
                            anchors.left: parent.left
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 8

                            Icon {
                                name: Icons.nav_stats
                                size: 17
                                color: Theme.primary
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            Text {
                                text: "Zaman Serisi & Trend Analizi"
                                font.pixelSize: Theme.fontLg
                                font.bold: true
                                font.family: Theme.fontFamily
                                color: Theme.textPrimary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        // Yıl ve Kategori Seçici
                        Row {
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 10

                            Text {
                                text: "Yıl:"
                                font.pixelSize: Theme.fontSm
                                font.bold: true
                                color: Theme.textSecondary
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            CustomComboBox {
                                id: trendYearCombo
                                width: 90
                                model: statsBridge.availableYears
                                currentIndex: 4 // Mevcut yıl
                                onActivated: {
                                    statsBridge.loadTrend(parseInt(currentText), trendCatCombo.currentText)
                                }
                            }

                            Text {
                                text: "Kategori:"
                                font.pixelSize: Theme.fontSm
                                font.bold: true
                                color: Theme.textSecondary
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            CustomComboBox {
                                id: trendCatCombo
                                width: 130
                                model: ["Hepsi"].concat(settingsBridge.typesList)
                                onActivated: {
                                    statsBridge.loadTrend(parseInt(trendYearCombo.currentText), currentText)
                                }
                            }
                        }
                    }

                    // Trend Özet Mini Kartları (Vektör İkonlu)
                    Row {
                        width: parent.width
                        spacing: 16

                        Rectangle {
                            width: (parent.width - 32) / 3
                            height: 68
                            radius: Theme.radiusMd
                            color: Theme.bgInput

                            Column {
                                anchors.centerIn: parent
                                spacing: 4

                                Row {
                                    spacing: 6
                                    anchors.horizontalCenter: parent.horizontalCenter

                                    Icon {
                                        name: Icons.calendar
                                        size: 11
                                        color: Theme.textMuted
                                        anchors.verticalCenter: parent.verticalCenter
                                    }

                                    Text {
                                        text: "YILLIK TOPLAM (" + statsBridge.trendYear + ")"
                                        font.pixelSize: Theme.fontXs - 1
                                        font.bold: true
                                        color: Theme.textMuted
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }

                                Text {
                                    text: statsBridge.trendTotal + " Aktivite"
                                    font.pixelSize: Theme.fontLg
                                    font.bold: true
                                    color: Theme.primaryLight
                                    anchors.horizontalCenter: parent.horizontalCenter
                                }
                            }
                        }

                        Rectangle {
                            width: (parent.width - 32) / 3
                            height: 68
                            radius: Theme.radiusMd
                            color: Theme.bgInput

                            Column {
                                anchors.centerIn: parent
                                spacing: 4

                                Row {
                                    spacing: 6
                                    anchors.horizontalCenter: parent.horizontalCenter

                                    Icon {
                                        name: Icons.nav_stats
                                        size: 11
                                        color: Theme.textMuted
                                        anchors.verticalCenter: parent.verticalCenter
                                    }

                                    Text {
                                        text: "AYLIK ORTALAMA"
                                        font.pixelSize: Theme.fontXs - 1
                                        font.bold: true
                                        color: Theme.textMuted
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }

                                Text {
                                    text: statsBridge.trendMonthlyAvg.toFixed(1) + " / Ay"
                                    font.pixelSize: Theme.fontLg
                                    font.bold: true
                                    color: Theme.successText
                                    anchors.horizontalCenter: parent.horizontalCenter
                                }
                            }
                        }

                        Rectangle {
                            width: (parent.width - 32) / 3
                            height: 68
                            radius: Theme.radiusMd
                            color: Theme.bgInput

                            Column {
                                anchors.centerIn: parent
                                spacing: 4

                                Row {
                                    spacing: 6
                                    anchors.horizontalCenter: parent.horizontalCenter

                                    Icon {
                                        name: Icons.trophy
                                        size: 11
                                        color: Theme.warning
                                        anchors.verticalCenter: parent.verticalCenter
                                    }

                                    Text {
                                        text: "EN AKTİF AY (ZİRVE)"
                                        font.pixelSize: Theme.fontXs - 1
                                        font.bold: true
                                        color: Theme.textMuted
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }

                                Text {
                                    text: statsBridge.trendPeakMonthName + " (" + statsBridge.trendPeakMonthCount + " Kayıt)"
                                    font.pixelSize: Theme.fontLg
                                    font.bold: true
                                    color: Theme.warningText
                                    anchors.horizontalCenter: parent.horizontalCenter
                                }
                            }
                        }
                    }

                    // İnteraktif Trend Çizgi / Alan Grafiği
                    TrendLineChart {
                        id: trendChart
                        width: parent.width
                        height: 270
                        dataModel: statsBridge.trendData
                        lineColor: statsBridge.trendCategory === "Hepsi" ? Theme.primary : Theme.categoryColor(statsBridge.trendCategory)
                        onMonthClicked: function(prefix, mName, count) {
                            if (count > 0) {
                                monthDetailModal.openMonth(prefix, mName, statsBridge.trendCategory)
                            }
                        }
                    }
                }
            }
        }
    }

    // ✨ MODALLAR ✨
    PdfExportModal {
        id: pdfExportModal
    }

    CategoryDetailModal {
        id: categoryDetailModal
    }

    CategoryDetailModal {
        id: monthDetailModal
    }
}
