// qml/components/CustomComboBox.qml
import QtQuick
import QtQuick.Controls
import "../theme"

ComboBox {
    id: control

    property int customRadius: Theme.radiusMd

    implicitWidth: 180
    implicitHeight: 38

    font.pixelSize: Theme.fontSm
    font.family: Theme.fontFamily

    delegate: ItemDelegate {
        id: itemDelegate
        width: control.width - 8
        height: 34
        highlighted: control.highlightedIndex === index

        contentItem: Text {
            text: (control.textRole && typeof modelData === "object" && modelData !== null && modelData[control.textRole] !== undefined)
                  ? String(modelData[control.textRole])
                  : (modelData !== undefined && modelData !== null ? String(modelData) : "")
            color: itemDelegate.hovered || control.currentIndex === index ? Theme.textPrimary : Theme.textSecondary
            font.pixelSize: Theme.fontSm
            font.weight: control.currentIndex === index ? Font.DemiBold : Font.Normal
            font.family: Theme.fontFamily
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
            leftPadding: 10
        }

        background: Rectangle {
            color: control.currentIndex === index ? Theme.primaryGlow : (itemDelegate.hovered ? Qt.rgba(Theme.borderLight.r, Theme.borderLight.g, Theme.borderLight.b, 0.35) : "transparent")
            radius: Theme.radiusSm
        }
    }

    indicator: Icon {
        x: control.width - width - 12
        y: control.topPadding + (control.availableHeight - height) / 2
        name: Icons.chevron_down
        size: 10
        color: control.pressed || control.popup.visible ? Theme.primaryLight : Theme.textMuted
    }

    contentItem: Text {
        leftPadding: 12
        rightPadding: control.indicator.width + 22
        text: control.displayText
        font: control.font
        color: Theme.textPrimary
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    background: Rectangle {
        implicitWidth: 140
        implicitHeight: 38
        color: Theme.bgInput
        border.color: control.popup.visible ? Theme.borderFocus : Theme.borderSubtle
        border.width: 1
        radius: control.customRadius

        Behavior on border.color { ColorAnimation { duration: Theme.animFast } }
    }

    popup: Popup {
        y: control.height + 4
        width: control.width
        implicitHeight: Math.min(contentItem.implicitHeight + 10, 240)
        padding: 4

        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: control.popup.visible ? control.delegateModel : null
            currentIndex: control.highlightedIndex
            ScrollIndicator.vertical: ScrollIndicator {}
        }

        background: Rectangle {
            color: Theme.bgCardElevated
            border.color: Theme.borderLight
            border.width: 1
            radius: Theme.radiusMd
        }
    }
}
