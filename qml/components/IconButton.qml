// qml/components/IconButton.qml
// Küçük, yalnızca ikonlu düğme (ipucu metniyle). Poster üstünde (overlay) ya da satır içinde kullanılır.
import QtQuick
import QtQuick.Controls
import "../theme"

Rectangle {
    id: root

    property string icon: ""
    property string tip: ""
    property int size: 36
    property int iconSize: 14
    property bool overlay: false          // true: poster üstünde, her temada koyu yarı saydam zemin + beyaz ikon
    property color accent: Theme.primary  // üzerine gelince vurgu rengi
    property alias enabled: area.enabled

    signal clicked()

    width: size
    height: size
    radius: Theme.radiusSm + 2
    color: overlay
        ? (area.containsMouse ? Qt.rgba(0, 0, 0, 0.85) : Qt.rgba(0, 0, 0, 0.65))
        : (area.containsMouse ? Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.18) : Theme.bgCardElevated)
    border.width: 1
    border.color: overlay ? Qt.rgba(1, 1, 1, area.containsMouse ? 0.5 : 0.25) : (area.containsMouse ? root.accent : Theme.borderSubtle)
    opacity: enabled ? 1 : 0.5

    Behavior on color { ColorAnimation { duration: Theme.animFast } }
    Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

    Icon {
        anchors.centerIn: parent
        name: root.icon
        size: root.iconSize
        color: root.overlay ? "#FFFFFF" : (area.containsMouse ? Theme.readableOn(root.accent) : Theme.textSecondary)
    }

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }

    ToolTip.visible: area.containsMouse && root.tip !== ""
    ToolTip.delay: 400
    ToolTip.text: root.tip
}
