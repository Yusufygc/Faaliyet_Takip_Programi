// qml/components/ThemeToggle.qml
import QtQuick
import "../theme"

Item {
    id: root

    property bool isCollapsed: false

    implicitWidth: isCollapsed ? 34 : 64
    implicitHeight: isCollapsed ? 34 : 30

    // --- Daraltılmış Mod: Tek İkon Buton ---
    Rectangle {
        visible: root.isCollapsed
        anchors.fill: parent
        radius: Theme.radiusMd
        color: collapsedHover.containsMouse ? Theme.bgCardElevated : "transparent"
        border.color: collapsedHover.containsMouse ? Theme.borderSubtle : "transparent"
        border.width: 1

        Icon {
            name: Theme.isDark ? Icons.moon : Icons.sun
            size: 14
            color: collapsedHover.containsMouse ? Theme.textPrimary : Theme.textMuted
            anchors.centerIn: parent
        }

        MouseArea {
            id: collapsedHover
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: settingsBridge.toggleTheme()
        }
    }

    // --- Genişletilmiş Mod: Linear-Stil Kompakt Segmented İkon Anahtarı ---
    Rectangle {
        id: track
        visible: !root.isCollapsed
        anchors.fill: parent
        radius: Theme.radiusMd
        color: Theme.bgInput
        border.color: Theme.borderSubtle
        border.width: 1

        Rectangle {
            id: thumb
            width: (parent.width - 6) / 2
            height: parent.height - 6
            radius: Theme.radiusSm
            anchors.verticalCenter: parent.verticalCenter
            x: Theme.isDark ? parent.width - width - 3 : 3
            color: Theme.bgCardElevated
            border.color: Theme.borderLight
            border.width: 1

            Behavior on x {
                NumberAnimation { duration: Theme.animNormal; easing.type: Easing.InOutQuad }
            }
        }

        Row {
            anchors.fill: parent
            anchors.margins: 3

            Item {
                width: (parent.width) / 2
                height: parent.height

                Icon {
                    name: Icons.sun
                    size: 12
                    color: !Theme.isDark ? Theme.textPrimary : Theme.textMuted
                    anchors.centerIn: parent
                }
            }

            Item {
                width: (parent.width) / 2
                height: parent.height

                Icon {
                    name: Icons.moon
                    size: 12
                    color: Theme.isDark ? Theme.primaryLight : Theme.textMuted
                    anchors.centerIn: parent
                }
            }
        }

        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: settingsBridge.toggleTheme()
        }
    }
}
