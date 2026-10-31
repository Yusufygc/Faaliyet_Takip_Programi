// qml/components/GenreSelector.qml
// Çoklu tür seçici: düğme + işaretlenebilir çip listesi (açılır pencere) + VE/VEYA geçişi.
import QtQuick
import QtQuick.Controls
import "../theme"

Item {
    id: root

    property var genres: []          // seçilebilir tür adları
    property var selected: []        // seçili tür adları (boş = hepsi)
    property string mode: "all"      // "all": seçilenlerin hepsi, "any": herhangi biri

    signal selectionRequested(var names)
    signal modeRequested(string mode)

    implicitWidth: 190
    implicitHeight: 42

    readonly property string summary: selected.length === 0
        ? "Hepsi"
        : (selected.length === 1 ? selected[0] : selected[0] + " +" + (selected.length - 1))

    function openPopup() { popup.open() }

    function toggle(name) {
        var list = selected.slice()
        var i = list.indexOf(name)
        if (i >= 0) list.splice(i, 1)
        else list.push(name)
        selectionRequested(list)
    }

    Rectangle {
        id: button
        anchors.fill: parent
        radius: Theme.radiusMd
        color: popup.visible ? Theme.bgInput : Theme.bgCard
        border.color: popup.visible ? Theme.primary : (root.selected.length > 0 ? Theme.primaryLight : Theme.borderSubtle)
        border.width: popup.visible ? 2 : 1

        Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

        Text {
            anchors.left: parent.left
            anchors.leftMargin: 14
            anchors.right: chevron.left
            anchors.rightMargin: 8
            anchors.verticalCenter: parent.verticalCenter
            text: root.summary
            font.pixelSize: Theme.fontSm
            font.family: Theme.fontFamily
            font.bold: root.selected.length > 0
            color: Theme.textPrimary
            elide: Text.ElideRight
        }

        Icon {
            id: chevron
            anchors.right: parent.right
            anchors.rightMargin: 12
            anchors.verticalCenter: parent.verticalCenter
            name: Icons.chevron_down
            size: 11
            color: Theme.textSecondary
        }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: popup.visible ? popup.close() : popup.open()
        }
    }

    Popup {
        id: popup
        y: root.height + 4
        width: 400
        padding: 14
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent

        background: Rectangle {
            color: Theme.bgSidebar
            border.color: Theme.borderLight
            border.width: 1
            radius: Theme.radiusMd
        }

        contentItem: Column {
            spacing: 12

            Flow {
                width: 372
                spacing: 8

                Repeater {
                    model: root.genres

                    Rectangle {
                        readonly property bool on: root.selected.indexOf(modelData) >= 0
                        height: 32
                        width: chipText.implicitWidth + 24
                        radius: 16
                        color: on ? Theme.primary : (chipMouse.containsMouse ? Theme.bgCardElevated : Theme.bgCard)
                        border.color: on ? Theme.primary : Theme.borderSubtle
                        border.width: 1

                        Behavior on color { ColorAnimation { duration: Theme.animFast } }

                        Text {
                            id: chipText
                            anchors.centerIn: parent
                            text: modelData
                            font.pixelSize: Theme.fontSm
                            font.family: Theme.fontFamily
                            font.bold: parent.on
                            color: parent.on ? Theme.textOnFilled(Theme.primary) : Theme.textSecondary
                        }

                        MouseArea {
                            id: chipMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.toggle(modelData)
                        }
                    }
                }
            }

            Rectangle { width: parent.width; height: 1; color: Theme.borderSubtle }

            Row {
                spacing: 8
                width: parent.width

                // VE / VEYA geçişi
                Repeater {
                    model: [
                        { "key": "all", "name": "Hepsini içersin" },
                        { "key": "any", "name": "Herhangi biri" }
                    ]

                    Rectangle {
                        readonly property bool on: root.mode === modelData.key
                        height: 32
                        width: modeText.implicitWidth + 24
                        radius: Theme.radiusSm + 2
                        color: on ? Theme.primaryGlow : "transparent"
                        border.color: on ? Theme.primary : Theme.borderSubtle
                        border.width: 1

                        Text {
                            id: modeText
                            anchors.centerIn: parent
                            text: modelData.name
                            font.pixelSize: Theme.fontSm
                            font.family: Theme.fontFamily
                            font.bold: parent.on
                            color: parent.on ? Theme.primaryLight : Theme.textSecondary
                        }

                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.modeRequested(modelData.key)
                        }
                    }
                }

                Item { width: 1; height: 1 }

                CustomButton {
                    text: "Temizle"
                    variant: "ghost"
                    enabled: root.selected.length > 0
                    onClicked: root.selectionRequested([])
                }
            }
        }
    }
}
