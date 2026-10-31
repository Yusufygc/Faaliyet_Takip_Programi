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

    Component.onCompleted: discoverBridge.fetchRecommendations()

    // Kayıt doğrudan eklenmez: ekleme formu önceden doldurulup açılır (Main.qml), kaydetme formdan yapılır.
    function handleQuickAdd(category, title, rating) {
        root.quickAddActivity(category, title, rating)
    }

    Column {
        anchors.fill: parent
        anchors.margins: 28
        spacing: 18

        // --- 1. Üst Başlık & Rastgele Butonu ---
        Item {
            width: parent.width
            height: 42

            Column {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                spacing: 4

                Text {
                    text: "Keşfet & Öneriler"
                    font.pixelSize: Theme.fontTitle
                    font.bold: true
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                }

                Text {
                    text: "Film, Dizi, Oyun ve Kitap dünyasından trend ve kült öneriler"
                    font.pixelSize: Theme.fontSm
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                }
            }

            CustomButton {
                text: "Rastgele Öneri Al"
                icon: Icons.random
                variant: "primary"
                fontSize: Theme.fontSm + 1
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                busy: discoverBridge.isLoading
                onClicked: discoverBridge.getRandomRecommendation(discoverBridge.activeCategory)
            }
        }

        // --- 2. Kategori Sekmeleri (Vektör İkonlu Film, Dizi, Oyun, Kitap) ---
        Row {
            spacing: 10

            Repeater {
                model: [
                    { "name": "Film",  "icon": Icons.film },
                    { "name": "Dizi",  "icon": Icons.tv },
                    { "name": "Oyun",  "icon": Icons.game },
                    { "name": "Kitap", "icon": Icons.book }
                ]

                Rectangle {
                    height: 42
                    implicitWidth: 125
                    radius: Theme.radiusMd
                    color: discoverBridge.activeCategory === modelData.name ? Theme.primary : (catMouse.containsMouse ? Theme.bgCardElevated : Theme.bgCard)
                    border.color: discoverBridge.activeCategory === modelData.name ? "transparent" : Theme.borderSubtle
                    border.width: 1

                    Behavior on color { ColorAnimation { duration: Theme.animFast } }

                    Row {
                        anchors.centerIn: parent
                        spacing: 8

                        Icon {
                            name: modelData.icon
                            size: 15
                            color: discoverBridge.activeCategory === modelData.name ? "#FFFFFF" : Theme.textSecondary
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        Text {
                            text: modelData.name
                            font.pixelSize: Theme.fontSm + 1
                            font.bold: true
                            font.family: Theme.fontFamily
                            color: discoverBridge.activeCategory === modelData.name ? "#FFFFFF" : Theme.textSecondary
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

        // --- 3. Filtre Çubuğu (Dönem, Tür & Türkçe Filtresi) ---
        Rectangle {
            width: parent.width
            height: 56
            radius: Theme.radiusLg
            color: Theme.bgCard
            border.color: Theme.borderSubtle
            border.width: 1

            Row {
                anchors.fill: parent
                anchors.margins: 8
                anchors.leftMargin: 16
                anchors.rightMargin: 16
                spacing: 16

                // Dönem
                Row {
                    spacing: 8
                    anchors.verticalCenter: parent.verticalCenter

                    Text {
                        text: "Dönem:"
                        font.pixelSize: Theme.fontSm
                        font.bold: true
                        color: Theme.textSecondary
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    CustomComboBox {
                        id: periodCombo
                        width: 210
                        textRole: "name"
                        model: discoverBridge.periods
                        // Kategori değişince dönem listesi değişir: seçili öğe köprüdeki etkin dönemle eşleşir
                        currentIndex: {
                            var ps = discoverBridge.periods
                            for (var i = 0; i < ps.length; i++)
                                if (ps[i].key === discoverBridge.activePeriod) return i
                            return 0
                        }
                        onActivated: {
                            var p = discoverBridge.periods[currentIndex]
                            if (p) discoverBridge.setPeriod(p.key)
                        }
                    }
                }

                // Tür Filtresi
                Row {
                    spacing: 8
                    anchors.verticalCenter: parent.verticalCenter

                    Text {
                        text: "Tür:"
                        font.pixelSize: Theme.fontSm
                        font.bold: true
                        color: Theme.textSecondary
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    CustomComboBox {
                        id: genreCombo
                        width: 160
                        model: discoverBridge.availableGenres
                        onActivated: discoverBridge.setGenre(currentText)
                    }
                }

                // Türkçe Yapımlar Filtresi (Şık CustomCheckBox)
                CustomCheckBox {
                    id: trCheck
                    text: "TR Türkçe Yapımlar"
                    anchors.verticalCenter: parent.verticalCenter
                    visible: discoverBridge.activeCategory !== "Oyun"
                    onToggled: function(isChecked) {
                        discoverBridge.setTurkishOnly(isChecked)
                    }
                }

                Item { width: 1; height: 1 }

                CustomButton {
                    text: "Yenile"
                    icon: Icons.refresh
                    variant: "secondary"
                    anchors.verticalCenter: parent.verticalCenter
                    onClicked: discoverBridge.refresh()
                }
            }
        }

        // --- 4. Medya Kartları Grid Alanı ---
        Item {
            width: parent.width
            height: parent.height - 200
            clip: true

            BusyIndicator {
                anchors.centerIn: parent
                running: discoverBridge.isLoading
                visible: discoverBridge.isLoading
                z: 10
            }

            EmptyState {
                anchors.centerIn: parent
                visible: discoverBridge.items.length === 0 && !discoverBridge.isLoading
                icon: Icons.search
                title: discoverBridge.missingKey !== "" ? (discoverBridge.missingKey + " Anahtarı Eksik") : "Sonuç Bulunamadı"
                description: discoverBridge.missingKey !== ""
                    ? ("Bu kategori için " + discoverBridge.missingKey + " API anahtarı gerekiyor. Ayarlar sayfasındaki API Anahtarları bölümünden girebilirsiniz.")
                    : "Seçtiğiniz kriterlere uygun içerik bulunamadı. Filtreleri değiştirmeyi ya da internet bağlantınızı kontrol etmeyi deneyin."
                actionText: discoverBridge.missingKey !== "" ? "Ayarları Aç" : "Yenile"
                onActionClicked: {
                    if (discoverBridge.missingKey !== "") root.openSettingsRequested()
                    else discoverBridge.refresh()
                }
            }

            GridView {
                id: discoverGrid
                anchors.fill: parent
                visible: discoverBridge.items.length > 0 && !discoverBridge.isLoading
                clip: true
                // Genişliğe göre sütun sayısı hesaplanır; hücreler tüm genişliği doldurur (Faaliyetler grid'iyle aynı).
                readonly property int minCellWidth: 235
                readonly property int cardGap: 20
                cellWidth: Math.floor(width / Math.max(1, Math.floor(width / minCellWidth)))
                cellHeight: Math.round((cellWidth - cardGap) * 1.5) + 132 + cardGap
                model: discoverBridge.items

                footer: Item {
                    width: discoverGrid.width
                    height: discoverBridge.hasMore ? 70 : 0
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

                  Rectangle {
                    id: card
                    // activitiesChanged bildirimi (totalCount) listeyle birlikte bu bağlamayı yeniler
                    readonly property bool added: { activityBridge.totalCount; return activityBridge.hasActivity(modelData.title, modelData.category) }
                    width: parent.width - discoverGrid.cardGap
                    height: parent.height - discoverGrid.cardGap
                    anchors.centerIn: parent
                    radius: Theme.radiusLg
                    color: mediaMouse.containsMouse ? Theme.bgCardElevated : Theme.bgCard
                    border.color: mediaMouse.containsMouse ? Theme.primary : Theme.borderSubtle
                    border.width: 1
                    clip: true

                    Behavior on color { ColorAnimation { duration: Theme.animFast } }

                    Column {
                        anchors.fill: parent
                        spacing: 0

                        // 1. Afiş Görseli (240px Dikey Poster)
                        Rectangle {
                            width: parent.width
                            height: Math.round(width * 1.5)
                            color: Theme.bgInput
                            clip: true

                            // Yükleniyor / Yoksa Gradyan
                            Rectangle {
                                anchors.fill: parent
                                gradient: Gradient {
                                    GradientStop { position: 0.0; color: Theme.categoryColor(modelData.category) }
                                    GradientStop { position: 1.0; color: Qt.darker(Theme.categoryColor(modelData.category), 2.2) }
                                }
                                opacity: posterImg.status === Image.Ready ? 0 : 0.65
                                Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }
                            }

                            // Kategori İkonu (Resim yokken)
                            Icon {
                                name: modelData.category === "Film" ? Icons.film : (modelData.category === "Dizi" ? Icons.tv : (modelData.category === "Oyun" ? Icons.game : Icons.book))
                                size: 40
                                color: "#FFFFFF"
                                opacity: 0.85
                                anchors.centerIn: parent
                                visible: posterImg.status !== Image.Ready
                            }

                            Image {
                                id: posterImg
                                anchors.fill: parent
                                source: (modelData.poster || modelData.image || "")
                                fillMode: Image.PreserveAspectCrop
                                sourceSize.width: 430
                                asynchronous: true
                            }

                            // Kategori Rozeti
                            Badge {
                                anchors.top: parent.top
                                anchors.left: parent.left
                                anchors.margins: 8
                                text: modelData.category
                                badgeColor: Theme.categoryColor(modelData.category)
                            }

                            // Zaten Ekli Rozeti (afişin sol altı)
                            Badge {
                                visible: card.added
                                anchors.bottom: parent.bottom
                                anchors.left: parent.left
                                anchors.margins: 8
                                text: "Faaliyetlerinde var"
                                badgeColor: Theme.success
                                filled: true
                            }

                            // Puan Rozeti
                            Rectangle {
                                anchors.top: parent.top
                                anchors.right: parent.right
                                anchors.margins: 8
                                width: 44
                                height: 24
                                radius: Theme.radiusSm
                                color: Qt.rgba(0, 0, 0, 0.75)
                                visible: modelData.rating > 0

                                Row {
                                    anchors.centerIn: parent
                                    spacing: 3

                                    Icon {
                                        name: Icons.star
                                        size: 10
                                        color: Theme.warning
                                        anchors.verticalCenter: parent.verticalCenter
                                    }

                                    Text {
                                        text: modelData.rating > 0 ? modelData.rating.toFixed(1) : ""
                                        font.pixelSize: Theme.fontXs
                                        font.bold: true
                                        color: "#FFFFFF"
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }
                            }
                        }

                        // 2. Bilgiler Alanı
                        Column {
                            width: parent.width
                            height: 132
                            padding: 10
                            spacing: 6

                            Text {
                                text: modelData.title
                                font.pixelSize: Theme.fontSm + 1
                                font.bold: true
                                font.family: Theme.fontFamily
                                color: Theme.textPrimary
                                elide: Text.ElideRight
                                width: parent.width - 20
                            }

                            Text {
                                text: modelData.overview || "Açıklama bulunmuyor."
                                font.pixelSize: Theme.fontXs - 1
                                font.family: Theme.fontFamily
                                color: Theme.textSecondary
                                wrapMode: Text.WordWrap
                                elide: Text.ElideRight
                                maximumLineCount: 2
                                width: parent.width - 20
                                height: 28  // sabit: açıklama 1 satır olsa da düğmeler kartlar arasında hizalı kalır
                            }

                            Item { width: 1; height: 1 }

                            // Faaliyetlerime Ekle Butonu
                            CustomButton {
                                text: card.added ? "Tekrar Ekle" : "Faaliyetlerime Ekle"
                                icon: Icons.add
                                variant: card.added ? "secondary" : "primary"
                                width: parent.width - 20
                                fontSize: Theme.fontXs
                                onClicked: root.handleQuickAdd(modelData.category, modelData.title, modelData.rating)
                            }
                        }
                    }

                    MouseArea {
                        id: mediaMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        z: -1
                        onClicked: {
                            previewModal.openWith(modelData)
                            discoverBridge.fetchItemDetails(modelData.category, modelData.id)
                        }
                    }
                  }
                }
            }
        }
    }

    // ✨ Rastgele Öneri Modalı ✨
    RandomPickModal {
        id: randomPickModal
        onAddRequested: function(cat, title, rat) {
            root.handleQuickAdd(cat, title, rat)
        }
    }

    // 🔎 İçerik Önizleme Modalı
    MediaPreviewModal {
        id: previewModal
        onAddRequested: function(cat, title, rat) {
            root.handleQuickAdd(cat, title, rat)
        }
    }

    Connections {
        target: discoverBridge
        function onRandomRecommendationFound(item) {
            randomPickModal.openWith(item)
        }
    }
}
