// qml/components/CompareButterflyChart.qml
import QtQuick
import QtQuick.Layouts
import "../theme"

Item {
    id: root

    property var categoryRows: []
    property int maxCount: 1
    property string periodALabel: "1. Dönem"
    property string periodBLabel: "2. Dönem"
    property string selectedCategory: ""
    property color colorA: "#6378E8"
    property color colorB: "#D69E4E"

    signal categorySelected(string categoryName)

    implicitWidth: 600
    implicitHeight: chartCol.implicitHeight

    Column {
        id: chartCol
        width: parent.width
        spacing: 6

        // Başlık / Lejant Satırı
        RowLayout {
            width: parent.width
            height: 26
            spacing: 12

            // Sol Lejant (1. Dönem)
            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                Row {
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 6

                    Text {
                        text: root.periodALabel
                        font.pixelSize: Theme.fontXs
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.readableOn(root.colorA)
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    Rectangle {
                        width: 8
                        height: 8
                        radius: 4
                        color: root.colorA
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
            }

            // Orta Başlık
            Text {
                Layout.preferredWidth: 118
                text: "Kategori"
                horizontalAlignment: Text.AlignHCenter
                font.pixelSize: Theme.fontXs
                font.weight: Font.Medium
                font.family: Theme.fontFamily
                color: Theme.textMuted
            }

            // Sağ Lejant (2. Dönem)
            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                Row {
                    anchors.left: parent.left
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 6

                    Rectangle {
                        width: 8
                        height: 8
                        radius: 4
                        color: root.colorB
                        anchors.verticalCenter: parent.verticalCenter
                    }

                    Text {
                        text: root.periodBLabel
                        font.pixelSize: Theme.fontXs
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.readableOn(root.colorB)
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
            }

            // Fark Başlığı
            Text {
                Layout.preferredWidth: 64
                text: "Fark"
                horizontalAlignment: Text.AlignRight
                font.pixelSize: Theme.fontXs
                font.weight: Font.Medium
                font.family: Theme.fontFamily
                color: Theme.textMuted
            }
        }

        Rectangle {
            width: parent.width
            height: 1
            color: Theme.borderSubtle
        }

        // Kategori Satırları (Merkezden iki yana açılan Butterfly çubukları)
        Repeater {
            model: root.categoryRows

            Rectangle {
                id: rowItem
                width: chartCol.width
                height: 38
                radius: Theme.radiusMd

                property bool isSelected: root.selectedCategory !== "" && root.selectedCategory === modelData.name
                property bool isDimmed: root.selectedCategory !== "" && root.selectedCategory !== modelData.name
                property int safeMax: Math.max(1, root.maxCount)

                color: isSelected ? Theme.bgCardElevated : (rowMouse.containsMouse ? Qt.rgba(Theme.bgCardElevated.r, Theme.bgCardElevated.g, Theme.bgCardElevated.b, 0.7) : "transparent")
                border.color: isSelected ? Theme.borderLight : "transparent"
                border.width: isSelected ? 1 : 0
                opacity: isDimmed ? 0.45 : 1.0

                Behavior on color { ColorAnimation { duration: Theme.animFast } }
                Behavior on opacity { NumberAnimation { duration: Theme.animFast } }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 8
                    anchors.rightMargin: 8
                    spacing: 12

                    // Sol Çubuk Alanı (sağa yaslı -> sola doğru büyür)
                    Item {
                        id: leftTrack
                        Layout.fillWidth: true
                        Layout.fillHeight: true

                        readonly property real availW: Math.max(0, width - 34)
                        readonly property real barW: modelData.countA > 0
                            ? Math.max(8, (modelData.countA / rowItem.safeMax) * availW)
                            : 0

                        // Arka kılavuz çizgi
                        Rectangle {
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            width: leftTrack.availW
                            height: 10
                            radius: 4
                            color: Qt.rgba(Theme.borderSubtle.r, Theme.borderSubtle.g, Theme.borderSubtle.b, 0.4)
                        }

                        // Değer çubuğu
                        Rectangle {
                            id: leftBar
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            width: leftTrack.barW
                            height: 10
                            radius: 4
                            color: root.colorA
                            Behavior on width { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic } }
                        }

                        Text {
                            anchors.right: leftBar.left
                            anchors.rightMargin: 8
                            anchors.verticalCenter: parent.verticalCenter
                            text: String(modelData.countA)
                            font.pixelSize: Theme.fontXs + 1
                            font.weight: modelData.countA > 0 ? Font.DemiBold : Font.Normal
                            font.family: Theme.fontFamily
                            color: modelData.countA > 0 ? Theme.textPrimary : Theme.textMuted
                        }
                    }

                    // Merkez Kategori Sütunu
                    Item {
                        Layout.preferredWidth: 118
                        Layout.fillHeight: true

                        Row {
                            anchors.centerIn: parent
                            spacing: 7

                            Rectangle {
                                width: 7
                                height: 7
                                radius: 3.5
                                color: modelData.color
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            Text {
                                text: modelData.name
                                font.pixelSize: Theme.fontSm
                                font.weight: rowItem.isSelected ? Font.DemiBold : Font.Medium
                                font.family: Theme.fontFamily
                                color: Theme.textPrimary
                                elide: Text.ElideRight
                                width: Math.min(implicitWidth, 96)
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }
                    }

                    // Sağ Çubuk Alanı (sola yaslı -> sağa doğru büyür)
                    Item {
                        id: rightTrack
                        Layout.fillWidth: true
                        Layout.fillHeight: true

                        readonly property real availW: Math.max(0, width - 34)
                        readonly property real barW: modelData.countB > 0
                            ? Math.max(8, (modelData.countB / rowItem.safeMax) * availW)
                            : 0

                        // Arka kılavuz çizgi
                        Rectangle {
                            anchors.left: parent.left
                            anchors.verticalCenter: parent.verticalCenter
                            width: rightTrack.availW
                            height: 10
                            radius: 4
                            color: Qt.rgba(Theme.borderSubtle.r, Theme.borderSubtle.g, Theme.borderSubtle.b, 0.4)
                        }

                        // Değer çubuğu
                        Rectangle {
                            id: rightBar
                            anchors.left: parent.left
                            anchors.verticalCenter: parent.verticalCenter
                            width: rightTrack.barW
                            height: 10
                            radius: 4
                            color: root.colorB
                            Behavior on width { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic } }
                        }

                        Text {
                            anchors.left: rightBar.right
                            anchors.leftMargin: 8
                            anchors.verticalCenter: parent.verticalCenter
                            text: String(modelData.countB)
                            font.pixelSize: Theme.fontXs + 1
                            font.weight: modelData.countB > 0 ? Font.DemiBold : Font.Normal
                            font.family: Theme.fontFamily
                            color: modelData.countB > 0 ? Theme.textPrimary : Theme.textMuted
                        }
                    }

                    // Fark Rozeti
                    Item {
                        Layout.preferredWidth: 64
                        Layout.fillHeight: true

                        Rectangle {
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            height: 22
                            implicitWidth: Math.max(40, deltaText.implicitWidth + 14)
                            radius: Theme.radiusSm
                            property int d: modelData.delta
                            color: d > 0
                                ? Qt.rgba(Theme.success.r, Theme.success.g, Theme.success.b, 0.14)
                                : (d < 0 ? Qt.rgba(Theme.danger.r, Theme.danger.g, Theme.danger.b, 0.14) : Theme.bgInput)
                            border.color: d > 0
                                ? Qt.rgba(Theme.success.r, Theme.success.g, Theme.success.b, 0.28)
                                : (d < 0 ? Qt.rgba(Theme.danger.r, Theme.danger.g, Theme.danger.b, 0.28) : Theme.borderSubtle)
                            border.width: 1

                            Text {
                                id: deltaText
                                anchors.centerIn: parent
                                text: modelData.delta > 0 ? ("+" + modelData.delta) : (modelData.delta < 0 ? String(modelData.delta) : "=")
                                font.pixelSize: Theme.fontXs
                                font.weight: Font.DemiBold
                                font.family: Theme.fontFamily
                                color: modelData.delta > 0 ? Theme.successText : (modelData.delta < 0 ? Theme.dangerText : Theme.textMuted)
                            }
                        }
                    }
                }

                MouseArea {
                    id: rowMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.categorySelected(modelData.name)
                }
            }
        }
    }
}
