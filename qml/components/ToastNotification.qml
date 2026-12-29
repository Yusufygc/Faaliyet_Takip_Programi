// qml/components/ToastNotification.qml
import QtQuick
import "../theme"

Item {
    id: root

    property string toastType: "info"
    property string title: ""
    property string message: ""
    property int duration: 4000

    implicitWidth: 340
    implicitHeight: 70
    opacity: 0
    y: 20
    visible: opacity > 0

    Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }
    Behavior on y { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic } }

    function show(type, titleText, messageText, customDuration) {
        toastType = type || "info"
        title = titleText || ""
        message = messageText || ""
        if (customDuration) duration = customDuration
        opacity = 1.0
        y = 0
        dismissTimer.restart()
    }

    function dismiss() {
        opacity = 0.0
        y = -20
    }

    Timer {
        id: dismissTimer
        interval: root.duration
        onTriggered: root.dismiss()
    }

    function getAccentColor() {
        if (toastType === "success") return Theme.success
        if (toastType === "error") return Theme.danger
        if (toastType === "warning") return Theme.warning
        return Theme.primary
    }

    function getIconName() {
        if (toastType === "success") return Icons.check
        if (toastType === "error") return Icons.error
        if (toastType === "warning") return Icons.warning
        return Icons.circle_info
    }

    Rectangle {
        id: toastCard
        anchors.fill: parent
        radius: Theme.radiusMd
        color: Theme.bgCardElevated
        border.color: Theme.borderLight
        border.width: 1
        clip: true

        Rectangle {
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            width: 3
            color: root.getAccentColor()
        }

        Row {
            anchors.fill: parent
            anchors.margins: 12
            anchors.leftMargin: 16
            spacing: 12

            // Vektör İkon Rozeti
            Rectangle {
                width: 30
                height: 30
                radius: Theme.radiusMd
                color: Qt.rgba(root.getAccentColor().r, root.getAccentColor().g, root.getAccentColor().b, 0.14)
                anchors.verticalCenter: parent.verticalCenter

                Icon {
                    anchors.centerIn: parent
                    name: root.getIconName()
                    size: 13
                    color: Theme.readableOn(root.getAccentColor())
                }
            }

            // Metinler
            Column {
                width: parent.width - 72
                anchors.verticalCenter: parent.verticalCenter
                spacing: 2

                Text {
                    text: root.title
                    font.pixelSize: Theme.fontSm
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                    elide: Text.ElideRight
                    width: parent.width
                }

                Text {
                    text: root.message
                    font.pixelSize: Theme.fontXs
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                    elide: Text.ElideRight
                    width: parent.width
                }
            }

            // Kapat Butonu
            Item {
                width: 22
                height: 22
                anchors.verticalCenter: parent.verticalCenter

                Icon {
                    anchors.centerIn: parent
                    name: Icons.close
                    size: 11
                    color: closeMouse.containsMouse ? Theme.textPrimary : Theme.textMuted
                }

                MouseArea {
                    id: closeMouse
                    anchors.fill: parent
                    anchors.margins: -4
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.dismiss()
                }
            }
        }
    }
}
