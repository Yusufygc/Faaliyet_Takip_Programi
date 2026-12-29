// qml/components/StatCard.qml
import QtQuick
import "../theme"

Rectangle {
    id: root

    property string title: ""
    property string value: "0"
    property string subtitle: ""
    property string icon: ""
    property string iconText: ""
    property color accentColor: Theme.primary

    implicitWidth: 220
    implicitHeight: 112
    radius: Theme.radiusLg
    color: Theme.bgCard
    border.color: mouseArea.containsMouse ? Theme.borderLight : Theme.borderSubtle
    border.width: 1
    clip: true

    Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

    Column {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        anchors.leftMargin: 18
        anchors.rightMargin: 18
        spacing: 6

        Row {
            width: parent.width
            spacing: 10

            // Minimal yuvarlatılmış kare ikon rozeti
            Rectangle {
                width: 26
                height: 26
                radius: Theme.radiusSm + 1
                color: Qt.rgba(root.accentColor.r, root.accentColor.g, root.accentColor.b, 0.12)
                border.color: Qt.rgba(root.accentColor.r, root.accentColor.g, root.accentColor.b, 0.24)
                border.width: 1
                anchors.verticalCenter: parent.verticalCenter

                Icon {
                    name: root.icon !== "" ? root.icon : Icons.nav_stats
                    size: 12
                    color: Theme.readableOn(root.accentColor)
                    anchors.centerIn: parent
                }
            }

            Text {
                text: root.title
                font.pixelSize: Theme.fontXs + 1
                font.weight: Font.Medium
                font.family: Theme.fontFamily
                color: Theme.textSecondary
                elide: Text.ElideRight
                width: parent.width - 36
                anchors.verticalCenter: parent.verticalCenter
            }
        }

        Text {
            text: root.value
            font.pixelSize: 26
            font.weight: Font.DemiBold
            font.family: Theme.fontFamily
            color: Theme.textPrimary
            elide: Text.ElideRight
            width: parent.width
        }

        Text {
            text: root.subtitle
            visible: root.subtitle !== ""
            font.pixelSize: Theme.fontXs
            font.family: Theme.fontFamily
            color: Theme.textMuted
            elide: Text.ElideRight
            width: parent.width
        }
    }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        hoverEnabled: true
    }
}
