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
            id: headerItem
            width: parent.width
            height: 42

            Column {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                spacing: 4

                Text {
                    text: "Keşfet & Öneriler"
                    font.pixelSize: Theme.fontTitle
                    font.weight: Font.DemiBold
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
                fontSize: Theme.fontSm
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                busy: discoverBridge.isLoading
                onClicked: discoverBridge.getRandomRecommendation(discoverBridge.activeCategory)
            }
        }

        // --- 2. Kategori Sekmeleri (Film, Dizi, Oyun, Kitap) + Arama ---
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
                    implicitWidth: 108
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
              width: Math.max(200, Math.min(360, tabsArea.width - tabsRow.width - 24))
              placeholderText: "Başlık ara (" + discoverBridge.activeCategory + ")..."
              icon: Icons.search
              onTextEdited: function(txt) { searchDebounce.restart() }
              onAccepted: discoverBridge.setSearchQuery(text)
          }

          Timer {
              id: searchDebounce
              interval: 450
              onTriggered: discoverBridge.setSearchQuery(searchInput.text)
          }
        }

        // --- 3. Filtre Çubuğu (Daha kompakt, sakin tasarım) ---
        Rectangle {
            id: filterBar
            width: parent.width
            height: filterFlow.implicitHeight + 12
            radius: Theme.radiusLg
            color: Theme.bgCard
            border.color: Theme.borderSubtle
            border.width: 1

            Flow {
                id: filterFlow
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                anchors.leftMargin: 14
                anchors.rightMargin: 14
                spacing: 10
                // Arama sırasında dönem/tür/Türkçe filtreleri uygulanmaz
                readonly property bool browsing: discoverBridge.searchQuery === ""

                // Dönem
                Row {
                    spacing: 8
                    enabled: filterFlow.browsing
                    opacity: enabled ? 1 : 0.45

                    Text {
                        text: "Dönem:"
                        font.pixelSize: Theme.fontSm
                        font.bold: true
                        color: Theme.textSecondary
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    CustomComboBox {
                        id: periodCombo
                        width: 180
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

                // Tür
                Row {
                    spacing: 8
                    enabled: filterFlow.browsing
                    opacity: enabled ? 1 : 0.45

                    Text {
                        text: "Tür:"
                        font.pixelSize: Theme.fontSm
                        font.bold: true
                        color: Theme.textSecondary
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    GenreSelector {
                        id: genreSelector
                        width: 170
                        genres: discoverBridge.availableGenres
                        selected: discoverBridge.activeGenres
                        mode: discoverBridge.genreMode
                        onSelectionRequested: function(names) { discoverBridge.setGenres(names) }
                        onModeRequested: function(mode) { discoverBridge.setGenreMode(mode) }
                    }
                }

                // Anime (yalnızca Film/Dizi): Animasyon + Japonca orijinal dil
                CustomCheckBox {
                    id: animeCheck
                    text: "Anime"
                    height: 42
                    visible: discoverBridge.activeCategory === "Film" || discoverBridge.activeCategory === "Dizi"
                    enabled: filterFlow.browsing
                    opacity: enabled ? 1 : 0.45
                    onToggled: function(isChecked) { discoverBridge.setAnime(isChecked) }
                }

                Binding { target: animeCheck; property: "checked"; value: discoverBridge.anime }

                // Yıl (onluk): tarih bazlı dönemlerde, Sana Özel'de ve aramada uygulanmaz
                Row {
                    spacing: 8
                    enabled: discoverBridge.yearFilterEnabled
                    opacity: enabled ? 1 : 0.45

                    Text {
                        text: "Yıl:"
                        font.pixelSize: Theme.fontSm
                        font.bold: true
                        color: Theme.textSecondary
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    CustomComboBox {
                        id: decadeCombo
                        width: 112
                        model: discoverBridge.decades
                        currentIndex: Math.max(0, discoverBridge.decades.indexOf(discoverBridge.decade))
                        onActivated: discoverBridge.setDecade(currentText)
                        ToolTip.visible: !discoverBridge.yearFilterEnabled && hovered
                        ToolTip.text: "Bu dönemde yıl aralığı kendiliğinden belirlenir"
                    }
                }

                // Türkçe Yapımlar Filtresi (Film, Dizi, Kitap)
                CustomCheckBox {
                    id: trCheck
                    text: "TR Türkçe Yapımlar"
                    height: 42
                    visible: discoverBridge.activeCategory !== "Oyun"
                    enabled: filterFlow.browsing
                    opacity: enabled ? 1 : 0.45
                    onToggled: function(isChecked) {
                        discoverBridge.setTurkishOnly(isChecked)
                    }
                }

                // Platform (yalnızca Oyun)
                Row {
                    spacing: 8
                    visible: discoverBridge.activeCategory === "Oyun"
                    enabled: filterFlow.browsing
                    opacity: enabled ? 1 : 0.45

                    Text {
                        text: "Platform:"
                        font.pixelSize: Theme.fontSm
                        font.bold: true
                        color: Theme.textSecondary
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    CustomComboBox {
                        width: 150
                        model: discoverBridge.platforms
                        onActivated: discoverBridge.setPlatform(currentText)
                    }
                }

                // Sırala (yüklenen sonuçlar üzerinde)
                Row {
                    spacing: 8

                    Text {
                        text: "Sırala:"
                        font.pixelSize: Theme.fontSm
                        font.bold: true
                        color: Theme.textSecondary
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    CustomComboBox {
                        id: sortCombo
                        width: 140
                        textRole: "name"
                        readonly property var options: [
                            { "key": "default", "name": "Varsayılan" },
                            { "key": "rating",  "name": "Puan (yüksek)" },
                            { "key": "year",    "name": "Yıl (yeni)" },
                            { "key": "title",   "name": "Ada göre (A-Z)" }
                        ]
                        model: options
                        onActivated: discoverBridge.setSortMode(options[currentIndex].key)
                    }
                }

                // En düşük puan (yüklenen sonuçlar üzerinde)
                Row {
                    spacing: 8

                    Text {
                        text: "Min puan:"
                        font.pixelSize: Theme.fontSm
                        font.bold: true
                        color: Theme.textSecondary
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    CustomComboBox {
                        id: minRatingCombo
                        width: 100
                        textRole: "name"
                        readonly property var options: [
                            { "value": 0, "name": "Hepsi" },
                            { "value": 6, "name": "6 ve üzeri" },
                            { "value": 7, "name": "7 ve üzeri" },
                            { "value": 8, "name": "8 ve üzeri" }
                        ]
                        model: options
                        onActivated: discoverBridge.setMinRating(options[currentIndex].value)
                    }
                }

                // +18 (porno/hentai) içerik anahtarı: kapalıyken her yerde süzülür; açmak onay ister
                CustomCheckBox {
                    id: adultCheck
                    text: "+18 içerik"
                    height: 42
                    onToggled: function(isChecked) {
                        if (isChecked) {
                            adultCheck.checked = false   // onaylanana kadar kapalı kalır
                            adultConfirm.open()
                        } else {
                            discoverBridge.setShowAdult(false)
                        }
                    }
                }

                Binding { target: adultCheck; property: "checked"; value: discoverBridge.showAdult }

                IconButton {
                    size: 42
                    iconSize: 15
                    icon: Icons.refresh
                    tip: "Yenile (önbelleği atlayıp yeniden çek)"
                    onClicked: discoverBridge.refresh()
                }
            }
        }

        // --- 4. Medya Kartları Grid Alanı ---
        Item {
            width: parent.width
            height: parent.height - headerItem.height - tabsArea.height - filterBar.height - 3 * parent.spacing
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
                    : (discoverBridge.emptyHint !== ""
                        ? discoverBridge.emptyHint
                        : "Seçtiğiniz kriterlere uygun içerik bulunamadı. Filtreleri değiştirmeyi (en düşük puanı düşürmeyi, gizlenenleri göstermeyi) ya da internet bağlantınızı kontrol etmeyi deneyin.")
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

                // Sona yaklaşınca sonraki sayfayı otomatik yükle (alttaki düğme yedek olarak kalır)
                onAtYEndChanged: {
                    if (atYEnd && count > 0 && discoverBridge.hasMore && !discoverBridge.isLoadingMore && !discoverBridge.isLoading)
                        discoverBridge.loadMore()
                }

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
                    border.color: mediaMouse.containsMouse ? Theme.borderLight : Theme.borderSubtle
                    border.width: 1
                    clip: true

                    Behavior on color { ColorAnimation { duration: Theme.animFast } }

                    Column {
                        anchors.fill: parent
                        spacing: 0

                        // 1. Afiş Görseli (Dikey Poster)
                        Rectangle {
                            width: parent.width
                            height: Math.round(width * 1.5)
                            color: "#0E0F14"
                            clip: true

                            // Linear Obsidian Mimari Fallback (özel kategoriler veya kapak yüklenmezse)
                            Rectangle {
                                anchors.fill: parent
                                visible: posterImg.status !== Image.Ready && discoverFallbackCover.status !== Image.Ready
                                gradient: Gradient {
                                    GradientStop { position: 0.0; color: "#171821" }
                                    GradientStop { position: 1.0; color: "#0E0F14" }
                                }
                            }

                            Rectangle {
                                anchors.fill: parent
                                visible: posterImg.status !== Image.Ready && discoverFallbackCover.status !== Image.Ready
                                gradient: Gradient {
                                    GradientStop { position: 0.0; color: Qt.rgba(Theme.categoryColor(modelData.category).r, Theme.categoryColor(modelData.category).g, Theme.categoryColor(modelData.category).b, 0.16) }
                                    GradientStop { position: 0.48; color: "transparent" }
                                }
                            }

                            Rectangle {
                                width: 58
                                height: 58
                                radius: 14
                                anchors.centerIn: parent
                                visible: posterImg.status !== Image.Ready && discoverFallbackCover.status !== Image.Ready
                                color: Qt.rgba(1, 1, 1, 0.03)
                                border.color: Qt.rgba(Theme.categoryColor(modelData.category).r, Theme.categoryColor(modelData.category).g, Theme.categoryColor(modelData.category).b, 0.30)
                                border.width: 1

                                Icon {
                                    name: Theme.categoryIcon(modelData.category)
                                    size: 22
                                    color: Qt.lighter(Theme.categoryColor(modelData.category), 1.25)
                                    anchors.centerIn: parent
                                }
                            }

                            Image {
                                id: discoverFallbackCover
                                anchors.fill: parent
                                source: Theme.categoryCover(modelData.category)
                                fillMode: Image.PreserveAspectCrop
                                sourceSize.width: 430
                                asynchronous: true
                                visible: posterImg.status !== Image.Ready && String(source) !== ""
                            }

                            Image {
                                id: posterImg
                                anchors.fill: parent
                                source: (modelData.poster || modelData.image || "")
                                fillMode: Image.PreserveAspectCrop
                                sourceSize.width: 430
                                asynchronous: true
                            }

                            Rectangle {
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.bottom: parent.bottom
                                height: 44
                                gradient: Gradient {
                                    GradientStop { position: 0.0; color: "transparent" }
                                    GradientStop { position: 1.0; color: Qt.rgba(11 / 255, 11 / 255, 15 / 255, 0.45) }
                                }
                            }

                            // Kategori Rozeti
                            Badge {
                                anchors.top: parent.top
                                anchors.left: parent.left
                                anchors.margins: 8
                                text: modelData.category
                                badgeColor: Theme.categoryColor(modelData.category)
                                filled: true
                            }

                            // İlgilenmiyorum (afişin sağ altı)
                            IconButton {
                                anchors.bottom: parent.bottom
                                anchors.right: parent.right
                                anchors.margins: 8
                                size: 30
                                iconSize: 12
                                overlay: true
                                icon: Icons.eye_slash
                                tip: "İlgilenmiyorum (öneriden gizle)"
                                onClicked: discoverBridge.hideItem(modelData.category, modelData.id, modelData.title)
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
                                font.pixelSize: Theme.fontXs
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
                            Row {
                                spacing: 6
                                width: parent.width - 20

                                CustomButton {
                                    text: card.added ? "Tekrar Ekle" : "Faaliyetlerime Ekle"
                                    icon: Icons.add
                                    variant: card.added ? "secondary" : "primary"
                                    width: parent.width - 36 - 6
                                    fontSize: Theme.fontXs
                                    onClicked: root.handleQuickAdd(modelData.category, modelData.title, modelData.rating)
                                }

                                IconButton {
                                    size: 36
                                    icon: Icons.bookmark
                                    tip: "Plana ekle (Hedefler > Keşfet Listem)"
                                    accent: Theme.accent
                                    onClicked: discoverBridge.addToPlans(modelData.category, modelData.title)
                                }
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

    ConfirmationModal {
        id: adultConfirm
        title: "Yetişkin İçerik"
        message: "+18 içerik açılırsa Keşfet'te yetişkinlere yönelik içerikler de listelenebilir. Göstermek istiyor musunuz?"
        confirmText: "Göster"
        cancelText: "Vazgeç"
        isDanger: false
        onConfirmed: discoverBridge.setShowAdult(true)
    }

    // ✨ Rastgele Öneri Modalı ✨
    RandomPickModal {
        id: randomPickModal
        onPlanRequested: function(cat, title) { discoverBridge.addToPlans(cat, title) }
        onHideRequested: function(cat, itemId, title) { discoverBridge.hideItem(cat, itemId, title) }
        onAddRequested: function(cat, title, rat) {
            root.handleQuickAdd(cat, title, rat)
        }
    }

    // 🔎 İçerik Önizleme Modalı
    MediaPreviewModal {
        id: previewModal
        onPlanRequested: function(cat, title) { discoverBridge.addToPlans(cat, title) }
        onHideRequested: function(cat, itemId, title) { discoverBridge.hideItem(cat, itemId, title) }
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
