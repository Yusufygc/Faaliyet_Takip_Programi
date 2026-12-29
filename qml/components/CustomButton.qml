// qml/components/CustomButton.qml
import QtQuick
import QtQuick.Controls
import "../theme"

Rectangle {
    id: root

    property string text: ""
    property string icon: ""
    property string iconText: ""
    property string variant: "primary" // primary, secondary, success, danger, ghost
    property bool busy: false
    property int fontSize: Theme.fontSm
    property bool fullWidth: false
    property alias enabled: mouseArea.enabled

    signal clicked()

    implicitWidth: fullWidth ? parent.width : (contentRow.implicitWidth + 28)
    implicitHeight: 36
    radius: Theme.radiusMd
    color: getBackgroundColor()
    border.color: getBorderColor()
    border.width: (variant === "secondary" || variant === "ghost" || variant === "primary") ? 1 : 0

    Behavior on color { ColorAnimation { duration: Theme.animFast } }
    Behavior on border.color { ColorAnimation { duration: Theme.animFast } }
    Behavior on scale { NumberAnimation { duration: Theme.animFast } }

    function getBackgroundColor() {
        if (!enabled) return Theme.bgCardElevated
        if (mouseArea.pressed) {
            if (variant === "primary") return Theme.primaryHover
            if (variant === "success") return "#1C8558"
            if (variant === "danger") return "#BA3B46"
            if (variant === "secondary") return Theme.bgInput
            return Theme.bgCardElevated
        }
        if (mouseArea.containsMouse) {
            if (variant === "primary") return "#6C77E0"
            if (variant === "success") return "#2CB57B"
            if (variant === "danger") return "#E35D68"
            if (variant === "secondary") return Theme.borderSubtle
            if (variant === "ghost") return Theme.bgCardElevated
            return Theme.primaryHover
        }
        if (variant === "primary") return Theme.primary
        if (variant === "success") return Theme.success
        if (variant === "danger") return Theme.danger
        if (variant === "secondary") return Theme.bgCardElevated
        if (variant === "ghost") return "transparent"
        return Theme.primary
    }

    function getBorderColor() {
        if (!enabled) return Theme.borderSubtle
        if (variant === "primary") return Qt.rgba(1, 1, 1, 0.14)
        if (mouseArea.containsMouse) {
            if (variant === "secondary" || variant === "ghost") return Theme.borderLight
        }
        if (variant === "secondary") return Theme.borderSubtle
        return "transparent"
    }

    function getTextColor() {
        if (!enabled) return Theme.textMuted
        if (variant === "ghost") {
            return mouseArea.containsMouse ? Theme.textPrimary : Theme.textSecondary
        }
        if (variant === "secondary") {
            return Theme.textPrimary
        }
        return "#FFFFFF"
    }

    Row {
        id: contentRow
        anchors.centerIn: parent
        spacing: 7
        opacity: busy ? 0 : 1

        Icon {
            name: root.icon
            size: root.fontSize
            visible: root.icon !== ""
            color: root.getTextColor()
            anchors.verticalCenter: parent.verticalCenter
        }

        Text {
            text: root.iconText
            visible: root.iconText !== "" && root.icon === ""
            font.pixelSize: root.fontSize
            font.family: Theme.fontFamily
            color: root.getTextColor()
            anchors.verticalCenter: parent.verticalCenter
        }

        Text {
            text: root.text
            visible: root.text !== ""
            font.pixelSize: root.fontSize
            font.weight: Font.DemiBold
            font.family: Theme.fontFamily
            color: root.getTextColor()
            anchors.verticalCenter: parent.verticalCenter
        }
    }

    BusyIndicator {
        anchors.centerIn: parent
        running: root.busy
        visible: root.busy
        width: 20
        height: 20
    }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: {
            if (!root.busy) root.clicked()
        }
        onPressed: root.scale = 0.99
        onReleased: root.scale = 1.0
        onCanceled: root.scale = 1.0
    }
}
