// qml/modals/MediaPreviewModal.qml
import QtQuick
import QtQuick.Controls
import "../theme"
import "../components"

Rectangle {
    id: root

    property var currentItem: null
    property var detailInfo: ({})
    property bool isOpen: false

    readonly property bool isGame: root.currentItem && root.currentItem.category === "Oyun"
    readonly property var similarItems: (root.detailInfo && root.detailInfo.similar) ? root.detailInfo.similar : []

    signal addRequested(string category, string title, real rating)
    signal planRequested(string category, string title)
    signal hideRequested(string category, var itemId, string title)
    signal similarClicked(var item)

    anchors.fill: parent
    color: Theme.bgModalOverlay
    visible: isOpen || opacity > 0
    opacity: 0
    z: 999

    Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }

    function openWith(item) {
        currentItem = item || null
        detailInfo = {}
        detailFlick.contentY = 0
        isOpen = true
        opacity = 1.0
    }

    function close() {
        isOpen = false
        opacity = 0.0
    }

    function buildDetailRows() {
        var rows = []
        var d = root.detailInfo || {}
        if (d.genres) rows.push({ label: "Tür", value: d.genres })
        if (d.runtime) rows.push({ label: "Süre", value: d.runtime })
        if (d.seasons) rows.push({ label: "Sezon", value: d.seasons })
        if (d.episodes) rows.push({ label: "Bölüm", value: d.episodes })
        if (d.playtime) rows.push({ label: "Oynama Süresi", value: d.playtime })
        if (d.metacritic && d.metacritic > 0) rows.push({ label: "Metacritic", value: String(d.metacritic) })
        if (d.cast) rows.push({ label: "Oyuncular", value: d.cast })
        if (d.platforms) rows.push({ label: "Platformlar", value: d.platforms })
        if (d.providers) rows.push({ label: "Nerede izlenir", value: d.providers })
        if (d.stores) rows.push({ label: "Satış noktaları", value: d.stores })
        if (d.author) rows.push({ label: "Yazar", value: d.author })
        if (d.publisher) rows.push({ label: "Yayınevi", value: d.publisher })
        if (d.pageCount) rows.push({ label: "Sayfa Sayısı", value: d.pageCount + " sayfa" })
        if (d.tagline) rows.push({ label: "Slogan", value: d.tagline })
        return rows
    }

    Connections {
        target: discoverBridge
        function onItemDetailsLoaded(details) {
            root.detailInfo = details || {}
        }
    }

    Rectangle {
        id: modalCard
        width: Math.min(parent.width - 48, 700)
        height: Math.min(parent.height - 72, Math.max(360, modalHeader.height + detailCol.implicitHeight + modalFooter.height + 96))
        anchors.centerIn: parent
        radius: Theme.radiusLg
        color: Theme.bgCard
        border.color: Theme.borderLight
        border.width: 1
        scale: root.opacity
        clip: true

        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutBack } }

        // Başlık
        Item {
            id: modalHeader
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.topMargin: 20
            anchors.leftMargin: 24
            anchors.rightMargin: 24
            height: 36

            Row {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                spacing: 8

                Icon {
                    name: Icons.search
                    size: 14
                    color: Theme.textSecondary
                    anchors.verticalCenter: parent.verticalCenter
                }

                Text {
                    text: "İçerik Önizleme"
                    font.pixelSize: Theme.fontLg
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                    anchors.verticalCenter: parent.verticalCenter
                }

                BusyIndicator {
                    width: 16
                    height: 16
                    running: discoverBridge.isLoadingDetails
                    visible: discoverBridge.isLoadingDetails
                    anchors.verticalCenter: parent.verticalCenter
                }
            }

            Rectangle {
                width: 32
                height: 32
                radius: 16
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                color: closeHover.containsMouse ? Theme.bgCardElevated : "transparent"

                Icon {
                    name: Icons.close
                    size: 12
                    color: closeHover.containsMouse ? Theme.textPrimary : Theme.textSecondary
                    anchors.centerIn: parent
                }

                MouseArea {
                    id: closeHover
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.close()
                }
            }
        }

        Rectangle {
            id: topDiv
            anchors.top: modalHeader.bottom
            anchors.topMargin: 12
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: 24
            anchors.rightMargin: 24
            height: 1
            color: Theme.borderSubtle
        }

        // Kaydırılabilir İçerik
        Flickable {
            id: detailFlick
            anchors.top: topDiv.bottom
            anchors.topMargin: 16
            anchors.bottom: modalFooter.top
            anchors.bottomMargin: 16
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: 24
            anchors.rightMargin: 24
            contentWidth: width
            contentHeight: detailCol.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds

            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            Column {
                id: detailCol
                width: detailFlick.width
                spacing: 18

                Row {
                    width: parent.width
                    spacing: 20

                    // Görsel (Oyun 16:9 yatay, diğerleri 2:3 dikey)
                    Rectangle {
                        width: root.isGame ? 256 : 172
                        height: root.isGame ? 144 : 258
                        radius: Theme.radiusMd
                        color: Theme.bgInput
                        border.color: Theme.borderSubtle
                        border.width: 1
                        clip: true

                        Image {
                            id: previewPosterImg
                            anchors.fill: parent
                            source: root.currentItem ? (root.currentItem.poster || root.currentItem.image || "") : ""
                            fillMode: Image.PreserveAspectCrop
                            sourceSize.width: 480
                            asynchronous: true
                        }

                        Image {
                            anchors.fill: parent
                            source: root.currentItem ? Theme.categoryCover(root.currentItem.category) : ""
                            fillMode: Image.PreserveAspectCrop
                            sourceSize.width: 480
                            asynchronous: true
                            visible: previewPosterImg.status !== Image.Ready && String(source) !== ""
                        }
                    }

                    // Detay Sütunu
                    Column {
                        id: infoCol
                        width: parent.width - (root.isGame ? 276 : 192)
                        spacing: 10

                        Flow {
                            width: parent.width
                            spacing: 6

                            Badge {
                                text: root.currentItem ? root.currentItem.category : ""
                                badgeColor: Theme.categoryColor(root.currentItem ? root.currentItem.category : "")
                                filled: true
                            }

                            Badge {
                                visible: text !== ""
                                text: root.currentItem && root.currentItem.year ? String(root.currentItem.year) : ""
                                badgeColor: Theme.textMuted
                            }

                            Rectangle {
                                visible: !!(root.currentItem && root.currentItem.rating > 0)
                                height: 22
                                implicitWidth: rateRow.implicitWidth + 12
                                radius: Theme.radiusSm
                                color: Qt.rgba(0, 0, 0, 0.55)
                                border.color: Theme.borderSubtle
                                border.width: 1

                                Row {
                                    id: rateRow
                                    anchors.centerIn: parent
                                    spacing: 4

                                    Icon {
                                        name: Icons.star
                                        size: 10
                                        color: Theme.warning
                                        anchors.verticalCenter: parent.verticalCenter
                                    }

                                    Text {
                                        text: root.currentItem && root.currentItem.rating ? root.currentItem.rating.toFixed(1) : "-"
                                        font.pixelSize: Theme.fontXs
                                        font.bold: true
                                        color: "#FFFFFF"
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }
                            }
                        }

                        Text {
                            text: root.currentItem ? root.currentItem.title : ""
                            font.pixelSize: Theme.fontLg + 2
                            font.weight: Font.DemiBold
                            font.family: Theme.fontFamily
                            color: Theme.textPrimary
                            wrapMode: Text.WordWrap
                            width: parent.width
                        }

                        Text {
                            visible: !!(root.currentItem && root.currentItem.reason)
                            text: root.currentItem ? (root.currentItem.reason || "") : ""
                            font.pixelSize: Theme.fontXs
                            font.weight: Font.Medium
                            font.family: Theme.fontFamily
                            color: Theme.primaryLight
                            width: parent.width
                            elide: Text.ElideRight
                        }

                        Text {
                            text: (root.detailInfo && root.detailInfo.description)
                                ? root.detailInfo.description
                                : (root.currentItem ? (root.currentItem.overview || "Açıklama bulunmuyor.") : "")
                            font.pixelSize: Theme.fontSm
                            font.family: Theme.fontFamily
                            color: Theme.textSecondary
                            wrapMode: Text.WordWrap
                            width: parent.width
                            lineHeight: 1.35
                        }

                        Column {
                            width: parent.width
                            spacing: 5
                            visible: repeaterDetails.count > 0

                            Repeater {
                                id: repeaterDetails
                                model: root.buildDetailRows()

                                Row {
                                    width: infoCol.width
                                    spacing: 6

                                    Text {
                                        text: modelData.label + ":"
                                        font.pixelSize: Theme.fontXs + 1
                                        font.weight: Font.DemiBold
                                        font.family: Theme.fontFamily
                                        color: Theme.textSecondary
                                        width: 92
                                    }

                                    Text {
                                        text: modelData.value
                                        font.pixelSize: Theme.fontXs + 1
                                        font.family: Theme.fontFamily
                                        color: Theme.textPrimary
                                        wrapMode: Text.WordWrap
                                        width: infoCol.width - 98
                                    }
                                }
                            }
                        }
                    }
                }

                // Benzer Yapımlar Şeridi
                Column {
                    visible: root.similarItems.length > 0
                    width: parent.width
                    spacing: 10

                    Rectangle { width: parent.width; height: 1; color: Theme.borderSubtle }

                    Text {
                        text: "Benzer Yapımlar"
                        font.pixelSize: Theme.fontSm
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.textPrimary
                    }

                    ListView {
                        width: parent.width
                        height: 148
                        orientation: ListView.Horizontal
                        spacing: 10
                        clip: true
                        boundsBehavior: Flickable.StopAtBounds
                        model: root.similarItems

                        delegate: Rectangle {
                            width: 96
                            height: 146
                            radius: Theme.radiusMd
                            color: simMouse.containsMouse ? Theme.bgCardElevated : Theme.bgInput
                            border.color: simMouse.containsMouse ? Theme.borderLight : Theme.borderSubtle
                            border.width: 1
                            clip: true

                            Column {
                                anchors.fill: parent
                                spacing: 0

                                Item {
                                    width: parent.width
                                    height: 112
                                    clip: true

                                    Image {
                                        id: simPosterImg
                                        anchors.fill: parent
                                        source: modelData.poster || modelData.image || ""
                                        fillMode: Image.PreserveAspectCrop
                                        sourceSize.width: 260
                                        asynchronous: true
                                    }

                                    Image {
                                        anchors.fill: parent
                                        source: Theme.categoryCover(modelData.category || "")
                                        fillMode: Image.PreserveAspectCrop
                                        sourceSize.width: 260
                                        asynchronous: true
                                        visible: simPosterImg.status !== Image.Ready && String(source) !== ""
                                    }
                                }

                                Item {
                                    width: parent.width
                                    height: 34

                                    Text {
                                        anchors.fill: parent
                                        anchors.margins: 5
                                        text: modelData.title
                                        font.pixelSize: 10
                                        font.weight: Font.Medium
                                        font.family: Theme.fontFamily
                                        color: Theme.textPrimary
                                        elide: Text.ElideRight
                                        verticalAlignment: Text.AlignVCenter
                                        maximumLineCount: 2
                                        wrapMode: Text.WordWrap
                                    }
                                }
                            }

                            MouseArea {
                                id: simMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.similarClicked(modelData)
                            }
                        }
                    }
                }
            }
        }

        // Alt Buton Satırı
        Item {
            id: modalFooter
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottomMargin: 20
            anchors.leftMargin: 24
            anchors.rightMargin: 24
            height: 40

            Rectangle {
                anchors.top: parent.top
                anchors.topMargin: -12
                width: parent.width
                height: 1
                color: Theme.borderSubtle
            }

            Row {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                spacing: 8

                IconButton {
                    size: 38
                    icon: Icons.bookmark
                    tip: "Listem'e ekle"
                    accent: Theme.primary
                    enabled: root.currentItem !== null && !(root.currentItem && root.currentItem.fromWatchlist)
                    onClicked: root.planRequested(root.currentItem.category, root.currentItem.title)
                }

                IconButton {
                    size: 38
                    icon: Icons.eye_slash
                    tip: "İlgilenmiyorum (önerilerden gizle)"
                    accent: Theme.danger
                    enabled: root.currentItem !== null && !(root.currentItem && root.currentItem.fromWatchlist)
                    onClicked: {
                        root.hideRequested(root.currentItem.category, root.currentItem.id, root.currentItem.title)
                        root.close()
                    }
                }

                CustomButton {
                    visible: !!(root.detailInfo && root.detailInfo.linkUrl)
                    text: (root.detailInfo && root.detailInfo.linkLabel) ? root.detailInfo.linkLabel : "Bağlantı"
                    icon: Icons.external
                    variant: "secondary"
                    onClicked: appBridge.openUrl(root.detailInfo.linkUrl)
                }
            }

            Row {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                spacing: 10

                CustomButton {
                    text: "Kapat"
                    variant: "secondary"
                    onClicked: root.close()
                }

                CustomButton {
                    text: "Faaliyetlerime Ekle"
                    icon: Icons.add
                    variant: "primary"
                    onClicked: {
                        if (root.currentItem) {
                            root.addRequested(
                                root.currentItem.category,
                                root.currentItem.title,
                                root.currentItem.rating || 0.0
                            )
                        }
                        root.close()
                    }
                }
            }
        }
    }

    MouseArea {
        anchors.fill: parent
        z: -1
        onClicked: root.close()
    }
}
