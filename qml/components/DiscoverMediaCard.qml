// qml/components/DiscoverMediaCard.qml
import QtQuick
import QtQuick.Controls
import "../theme"

Rectangle {
    id: card

    property var itemData: ({})
    property bool isLandscape: false
    property bool showCategoryBadge: false
    property bool inPlans: false

    readonly property string itemTitle: itemData && itemData.title ? String(itemData.title) : ""
    readonly property string itemCategory: itemData && itemData.category ? String(itemData.category) : "Film"
    readonly property string itemYear: itemData && itemData.year ? String(itemData.year) : ""
    readonly property real itemRating: itemData && itemData.rating ? Number(itemData.rating) : 0
    readonly property string itemReason: itemData && itemData.reason ? String(itemData.reason) : ""
    readonly property string itemOverview: itemData && itemData.overview ? String(itemData.overview) : "Açıklama bulunmuyor."
    readonly property string itemPoster: itemData ? String(itemData.poster || itemData.image || "") : ""
    readonly property bool added: {
        activityBridge.totalCount
        return itemTitle !== "" ? activityBridge.hasActivity(itemTitle, itemCategory) : false
    }

    readonly property int mediaHeight: Math.round(width * (isLandscape ? 9.0 / 16.0 : 1.5))
    readonly property int infoHeight: isLandscape ? 116 : 124

    signal cardClicked(var item)
    signal quickAdd(string category, string title, real rating)
    signal addToPlan(string category, string title)
    signal hideRequested(string category, var itemId, string title)

    function syncPlanState() {
        inPlans = (itemTitle !== "") && discoverBridge.isInPlans(itemCategory, itemTitle)
    }

    onItemDataChanged: syncPlanState()
    Component.onCompleted: syncPlanState()

    Connections {
        target: discoverBridge
        function onPlansStateChanged() {
            card.syncPlanState()
        }
    }

    height: mediaHeight + infoHeight
    radius: Theme.radiusLg
    color: mediaMouse.containsMouse ? Theme.bgCardElevated : Theme.bgCard
    border.color: mediaMouse.containsMouse ? Theme.borderLight : Theme.borderSubtle
    border.width: 1
    clip: true

    Behavior on color { ColorAnimation { duration: Theme.animFast } }
    Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

    Column {
        anchors.fill: parent
        spacing: 0

        // 1. Görsel Alanı (Dikey 2:3 veya Oyun için Yatay 16:9)
        Rectangle {
            width: parent.width
            height: card.mediaHeight
            color: "#0E0F14"
            clip: true

            // Mimari fallback (kapak görseli yoksa)
            Rectangle {
                anchors.fill: parent
                visible: posterImg.status !== Image.Ready && fallbackCover.status !== Image.Ready
                gradient: Gradient {
                    GradientStop { position: 0.0; color: "#171821" }
                    GradientStop { position: 1.0; color: "#0E0F14" }
                }
            }

            Rectangle {
                anchors.fill: parent
                visible: posterImg.status !== Image.Ready && fallbackCover.status !== Image.Ready
                gradient: Gradient {
                    GradientStop {
                        position: 0.0
                        color: Qt.rgba(Theme.categoryColor(card.itemCategory).r, Theme.categoryColor(card.itemCategory).g, Theme.categoryColor(card.itemCategory).b, 0.16)
                    }
                    GradientStop { position: 0.5; color: "transparent" }
                }
            }

            Rectangle {
                width: 48
                height: 48
                radius: 12
                anchors.centerIn: parent
                visible: posterImg.status !== Image.Ready && fallbackCover.status !== Image.Ready
                color: Qt.rgba(1, 1, 1, 0.03)
                border.color: Qt.rgba(Theme.categoryColor(card.itemCategory).r, Theme.categoryColor(card.itemCategory).g, Theme.categoryColor(card.itemCategory).b, 0.30)
                border.width: 1

                Icon {
                    name: Theme.categoryIcon(card.itemCategory)
                    size: 20
                    color: Qt.lighter(Theme.categoryColor(card.itemCategory), 1.25)
                    anchors.centerIn: parent
                }
            }

            Image {
                id: fallbackCover
                anchors.fill: parent
                source: Theme.categoryCover(card.itemCategory)
                fillMode: Image.PreserveAspectCrop
                sourceSize.width: card.isLandscape ? 520 : 380
                asynchronous: true
                visible: posterImg.status !== Image.Ready && String(source) !== ""
            }

            Image {
                id: posterImg
                anchors.fill: parent
                source: card.itemPoster
                fillMode: Image.PreserveAspectCrop
                sourceSize.width: card.isLandscape ? 520 : 380
                asynchronous: true
            }

            // Alt yumuşak vignette
            Rectangle {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                height: 48
                gradient: Gradient {
                    GradientStop { position: 0.0; color: "transparent" }
                    GradientStop { position: 1.0; color: Qt.rgba(11 / 255, 11 / 255, 15 / 255, 0.62) }
                }
            }

            // Sol üst: Kategori rozeti veya Yıl rozeti
            Badge {
                visible: card.showCategoryBadge
                anchors.top: parent.top
                anchors.left: parent.left
                anchors.margins: 8
                text: card.itemCategory
                badgeColor: Theme.categoryColor(card.itemCategory)
                filled: true
            }

            Rectangle {
                visible: !card.showCategoryBadge && card.itemYear !== "" && card.itemYear !== "Bili"
                anchors.top: parent.top
                anchors.left: parent.left
                anchors.margins: 8
                height: 22
                implicitWidth: yearText.implicitWidth + 12
                radius: Theme.radiusSm
                color: Qt.rgba(11 / 255, 11 / 255, 15 / 255, 0.72)
                border.color: Qt.rgba(1, 1, 1, 0.12)
                border.width: 1

                Text {
                    id: yearText
                    anchors.centerIn: parent
                    text: card.itemYear
                    font.pixelSize: Theme.fontXs - 1
                    font.weight: Font.Medium
                    font.family: Theme.fontFamily
                    color: "#E4E6EE"
                }
            }

            // Sağ üst: Puan rozeti
            Rectangle {
                anchors.top: parent.top
                anchors.right: parent.right
                anchors.margins: 8
                height: 22
                implicitWidth: ratingRow.implicitWidth + 12
                radius: Theme.radiusSm
                color: Qt.rgba(11 / 255, 11 / 255, 15 / 255, 0.76)
                border.color: Qt.rgba(1, 1, 1, 0.12)
                border.width: 1
                visible: card.itemRating > 0

                Row {
                    id: ratingRow
                    anchors.centerIn: parent
                    spacing: 3

                    Icon {
                        name: Icons.star
                        size: 9
                        color: Theme.warning
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    Text {
                        text: card.itemRating > 0 ? card.itemRating.toFixed(1) : ""
                        font.pixelSize: Theme.fontXs - 1
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: "#FFFFFF"
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
            }

            // Sol alt: Durum rozeti (Faaliyetlerinde / Listem'de)
            Badge {
                visible: card.added || card.inPlans
                anchors.bottom: parent.bottom
                anchors.left: parent.left
                anchors.margins: 8
                text: card.added ? "Faaliyetlerinde" : "Listem'de"
                badgeColor: card.added ? Theme.success : Theme.primary
                filled: true
            }

            // Sağ alt: İlgilenmiyorum
            IconButton {
                anchors.bottom: parent.bottom
                anchors.right: parent.right
                anchors.margins: 8
                size: 28
                iconSize: 11
                overlay: true
                icon: Icons.eye_slash
                tip: "İlgilenmiyorum (önerilerden gizle)"
                opacity: mediaMouse.containsMouse ? 1.0 : 0.45
                onClicked: card.hideRequested(card.itemCategory, card.itemData.id, card.itemTitle)

                Behavior on opacity { NumberAnimation { duration: Theme.animFast } }
            }
        }

        // 2. Bilgi ve Aksiyon Alanı
        Item {
            width: parent.width
            height: card.infoHeight

            Column {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.leftMargin: 11
                anchors.rightMargin: 11
                anchors.topMargin: 10
                spacing: 4

                Text {
                    text: card.itemTitle
                    font.pixelSize: Theme.fontSm
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                    elide: Text.ElideRight
                    width: parent.width
                }

                Text {
                    visible: card.itemReason !== ""
                    text: card.itemReason
                    font.pixelSize: Theme.fontXs - 1
                    font.weight: Font.Medium
                    font.family: Theme.fontFamily
                    color: Theme.primaryLight
                    elide: Text.ElideRight
                    width: parent.width
                    height: card.isLandscape ? 20 : 30
                    verticalAlignment: Text.AlignTop
                }

                Text {
                    visible: card.itemReason === ""
                    text: card.itemOverview
                    font.pixelSize: Theme.fontXs - 1
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                    wrapMode: Text.WordWrap
                    elide: Text.ElideRight
                    maximumLineCount: card.isLandscape ? 1 : 2
                    width: parent.width
                    height: card.isLandscape ? 20 : 30
                }
            }

            Row {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.leftMargin: 11
                anchors.rightMargin: 11
                anchors.bottomMargin: 10
                spacing: 6

                CustomButton {
                    text: card.added ? "Tekrar Ekle" : "Ekle"
                    icon: Icons.add
                    variant: card.added ? "secondary" : "primary"
                    width: parent.width - 36 - 6
                    fontSize: Theme.fontXs
                    onClicked: card.quickAdd(card.itemCategory, card.itemTitle, card.itemRating)
                }

                IconButton {
                    size: 36
                    iconSize: 13
                    icon: Icons.bookmark
                    tip: card.inPlans ? "Listem'de kayıtlı" : "Listem'e ekle"
                    accent: Theme.primary
                    color: card.inPlans ? Qt.rgba(Theme.primary.r, Theme.primary.g, Theme.primary.b, 0.22) : Theme.bgCardElevated
                    border.color: card.inPlans ? Theme.primary : Theme.borderSubtle
                    onClicked: card.addToPlan(card.itemCategory, card.itemTitle)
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
        onClicked: card.cardClicked(card.itemData)
    }
}
