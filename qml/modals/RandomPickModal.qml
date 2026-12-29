// qml/modals/RandomPickModal.qml
import QtQuick
import QtQuick.Controls
import "../theme"
import "../components"

Rectangle {
    id: root

    property var currentItem: null
    property bool isOpen: false
    readonly property bool isGame: root.currentItem && root.currentItem.category === "Oyun"
    readonly property bool fromWatchlist: !!(root.currentItem && root.currentItem.fromWatchlist)

    signal addRequested(string category, string title, real rating)
    signal planRequested(string category, string title)
    signal hideRequested(string category, var itemId, string title)
    signal detailsRequested(var item)

    anchors.fill: parent
    color: Theme.bgModalOverlay
    visible: isOpen || opacity > 0
    opacity: 0
    z: 999

    Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }

    function openWith(item) {
        currentItem = item || null
        isOpen = true
        opacity = 1.0
    }

    function close() {
        isOpen = false
        opacity = 0.0
    }

    Rectangle {
        id: modalCard
        width: Math.min(parent.width - 40, 580)
        implicitHeight: modalContent.implicitHeight + 48
        anchors.centerIn: parent
        radius: Theme.radiusLg
        color: Theme.bgCard
        border.color: Theme.borderLight
        border.width: 1
        scale: root.opacity

        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutBack } }

        Column {
            id: modalContent
            anchors.fill: parent
            anchors.margins: 24
            spacing: 16

            // Başlık
            Row {
                width: parent.width

                Column {
                    width: parent.width - 40
                    spacing: 4

                    Row {
                        spacing: 8
                        Icon {
                            name: root.fromWatchlist ? Icons.bookmark : Icons.random
                            size: 14
                            color: Theme.primaryLight
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        Text {
                            text: root.fromWatchlist ? "Listem'den Rastgele Seçim" : "Günün Rastgele Önerisi"
                            font.pixelSize: Theme.fontLg
                            font.weight: Font.DemiBold
                            font.family: Theme.fontFamily
                            color: Theme.textPrimary
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    Text {
                        text: root.fromWatchlist
                            ? "Sırada bekleyen içeriklerinden rastgele biri seçildi"
                            : "Aktif filtrelerine göre senin için seçilen öneri"
                        font.pixelSize: Theme.fontXs
                        font.family: Theme.fontFamily
                        color: Theme.textSecondary
                    }
                }

                Rectangle {
                    width: 32
                    height: 32
                    radius: 16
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

            Rectangle { width: parent.width; height: 1; color: Theme.borderSubtle }

            // İçerik (Poster / Yatay 16:9 + Bilgiler)
            Row {
                width: parent.width
                spacing: 18

                Rectangle {
                    width: root.isGame ? 210 : 130
                    height: root.isGame ? 118 : 192
                    radius: Theme.radiusMd
                    color: Theme.bgInput
                    border.color: Theme.borderSubtle
                    border.width: 1
                    clip: true

                    Image {
                        id: randPosterImg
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
                        visible: randPosterImg.status !== Image.Ready && String(source) !== ""
                    }
                }

                Column {
                    width: parent.width - (root.isGame ? 228 : 148)
                    spacing: 8

                    Row {
                        spacing: 6

                        Badge {
                            text: root.currentItem ? root.currentItem.category : ""
                            badgeColor: Theme.categoryColor(root.currentItem ? root.currentItem.category : "")
                            filled: true
                        }

                        Rectangle {
                            visible: !!(root.currentItem && root.currentItem.rating > 0)
                            height: 22
                            implicitWidth: rateRow.implicitWidth + 12
                            radius: Theme.radiusSm
                            color: Qt.rgba(0, 0, 0, 0.6)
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

                        Badge {
                            text: root.currentItem ? (root.currentItem.year || "") : ""
                            badgeColor: Theme.textMuted
                            visible: text !== ""
                        }
                    }

                    Text {
                        text: root.currentItem ? root.currentItem.title : ""
                        font.pixelSize: Theme.fontLg
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.textPrimary
                        wrapMode: Text.WordWrap
                        width: parent.width
                    }

                    Text {
                        text: root.currentItem ? (root.currentItem.overview || "Açıklama bulunmuyor.") : ""
                        font.pixelSize: Theme.fontXs
                        font.family: Theme.fontFamily
                        color: Theme.textSecondary
                        wrapMode: Text.WordWrap
                        width: parent.width
                        maximumLineCount: 4
                        elide: Text.ElideRight
                    }
                }
            }

            // Butonlar
            Item {
                width: parent.width
                height: 44

                Row {
                    anchors.left: parent.left
                    anchors.bottom: parent.bottom
                    spacing: 8

                    IconButton {
                        visible: !root.fromWatchlist
                        size: 38
                        icon: Icons.bookmark
                        tip: "Listem'e ekle"
                        accent: Theme.primary
                        enabled: root.currentItem !== null
                        onClicked: root.planRequested(root.currentItem.category, root.currentItem.title)
                    }

                    IconButton {
                        visible: !root.fromWatchlist
                        size: 38
                        icon: Icons.eye_slash
                        tip: "İlgilenmiyorum (önerilerden gizle)"
                        accent: Theme.danger
                        enabled: root.currentItem !== null
                        onClicked: {
                            root.hideRequested(root.currentItem.category, root.currentItem.id, root.currentItem.title)
                            root.close()
                        }
                    }

                    CustomButton {
                        visible: !root.fromWatchlist && root.currentItem !== null
                        text: "Detaylar"
                        variant: "ghost"
                        onClicked: {
                            var item = root.currentItem
                            root.close()
                            root.detailsRequested(item)
                        }
                    }
                }

                Row {
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    spacing: 8

                    CustomButton {
                        text: "Başka Seç"
                        icon: Icons.refresh
                        variant: "secondary"
                        busy: discoverBridge.isLoading
                        onClicked: discoverBridge.getRandomRecommendation(
                            root.currentItem ? root.currentItem.category : "Tümü",
                            root.fromWatchlist
                        )
                    }

                    CustomButton {
                        text: "Ekle"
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
    }

    MouseArea {
        anchors.fill: parent
        z: -1
        onClicked: root.close()
    }
}
