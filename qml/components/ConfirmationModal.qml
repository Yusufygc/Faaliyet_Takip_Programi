// qml/components/ConfirmationModal.qml
import QtQuick
import QtQuick.Controls
import "../theme"

Rectangle {
    id: root

    property string title: "Emin misiniz?"
    property string message: "Bu işlemi onaylıyor musunuz?"
    property string confirmText: "Sil"
    property string cancelText: "İptal"
    property bool isDanger: true

    signal confirmed()
    signal cancelled()

    anchors.fill: parent
    color: Theme.bgModalOverlay
    visible: opacity > 0
    opacity: 0
    z: 999

    Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }

    function open() {
        opacity = 1.0
    }

    function close() {
        opacity = 0.0
        cancelled()
    }

    // Modal Pencere Kartı
    Rectangle {
        id: modalCard
        width: Math.min(parent.width - 40, 420)
        implicitHeight: contentCol.implicitHeight + 48
        anchors.centerIn: parent
        radius: Theme.radiusLg
        color: Theme.bgCard
        border.color: Theme.borderLight
        border.width: 1
        scale: root.opacity

        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutBack } }

        Column {
            id: contentCol
            anchors.fill: parent
            anchors.margins: 24
            spacing: 16

            Row {
                spacing: 12
                width: parent.width

                Rectangle {
                    width: 34
                    height: 34
                    radius: Theme.radiusMd
                    color: Qt.rgba((root.isDanger ? Theme.danger : Theme.primary).r, (root.isDanger ? Theme.danger : Theme.primary).g, (root.isDanger ? Theme.danger : Theme.primary).b, 0.14)
                    anchors.verticalCenter: parent.verticalCenter

                    Icon {
                        name: root.isDanger ? Icons.warning : Icons.circle_info
                        size: 15
                        color: root.isDanger ? Theme.dangerText : Theme.primaryLight
                        anchors.centerIn: parent
                    }
                }

                Text {
                    text: root.title
                    font.pixelSize: Theme.fontLg
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                    anchors.verticalCenter: parent.verticalCenter
                }
            }

            Text {
                text: root.message
                font.pixelSize: Theme.fontSm
                font.family: Theme.fontFamily
                color: Theme.textSecondary
                wrapMode: Text.WordWrap
                width: parent.width
            }

            Item { width: 1; height: 8 }

            Row {
                anchors.right: parent.right
                spacing: 12

                CustomButton {
                    text: root.cancelText
                    variant: "ghost"
                    onClicked: {
                        root.opacity = 0.0
                        root.cancelled()
                    }
                }

                CustomButton {
                    text: root.confirmText
                    variant: root.isDanger ? "danger" : "primary"
                    onClicked: {
                        root.opacity = 0.0
                        root.confirmed()
                    }
                }
            }
        }
    }

    MouseArea {
        anchors.fill: parent
        z: -1
        onClicked: {
            root.opacity = 0.0
            root.cancelled()
        }
    }
}
