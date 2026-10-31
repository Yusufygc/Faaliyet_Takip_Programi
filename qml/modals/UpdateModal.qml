// qml/modals/UpdateModal.qml
// Uygulama içi güncelleme penceresi (UpdateBridge: "updateBridge" bağlam özelliği).
import QtQuick
import QtQuick.Controls
import "../theme"
import "../components"

Rectangle {
    id: root

    readonly property string st: updateBridge.state
    readonly property bool open: updateBridge.dialogOpen

    anchors.fill: parent
    color: Theme.bgModalOverlay
    visible: opacity > 0
    opacity: open ? 1 : 0
    z: 998

    Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }

    // Arka plana tıklamak yalnızca meşgul değilken kapatır; olayları alta geçirmez.
    MouseArea {
        anchors.fill: parent
        onClicked: if (!updateBridge.busy) updateBridge.closeDialog()
    }

    Rectangle {
        id: card
        width: Math.min(parent.width - 40, 520)
        implicitHeight: contentCol.implicitHeight + 48
        height: implicitHeight
        anchors.centerIn: parent
        radius: Theme.radiusLg
        color: Theme.bgSidebar
        border.color: root.st === "error" ? Theme.warning : Theme.primary
        border.width: 1
        scale: root.opacity

        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutBack } }

        // Kart içine tıklama arka plana geçmesin
        MouseArea { anchors.fill: parent }

        Column {
            id: contentCol
            anchors.fill: parent
            anchors.margins: 24
            spacing: 14

            Text {
                width: parent.width
                text: root.st === "available" ? "Yeni sürüm var" : "Güncelleme"
                font.pixelSize: Theme.fontLg
                font.bold: true
                font.family: Theme.fontFamily
                color: Theme.textPrimary
            }

            Text {
                width: parent.width
                visible: text.length > 0
                text: root.st === "available"
                    ? "Sürüm " + updateBridge.newVersion + " yayınlandı (yüklü sürüm: " + updateBridge.currentVersion + ")."
                    : updateBridge.message
                font.pixelSize: Theme.fontSm
                font.family: Theme.fontFamily
                color: root.st === "error" ? Theme.warningText : Theme.textSecondary
                wrapMode: Text.WordWrap
            }

            // Sürüm notları (düz metin)
            Rectangle {
                width: parent.width
                height: 130
                visible: root.st === "available" && updateBridge.notes.length > 0
                radius: Theme.radiusSm
                color: Theme.bgInput
                clip: true

                ScrollView {
                    anchors.fill: parent
                    anchors.margins: 8
                    TextArea {
                        readOnly: true
                        text: updateBridge.notes
                        textFormat: TextEdit.PlainText
                        wrapMode: TextEdit.Wrap
                        font.pixelSize: Theme.fontXs + 1
                        font.family: Theme.fontFamily
                        color: Theme.textSecondary
                        background: null
                    }
                }
            }

            ProgressBar {
                width: parent.width
                visible: root.st === "downloading"
                from: 0
                to: 1
                value: updateBridge.progress
            }

            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                running: root.st === "checking" || root.st === "installing" || root.st === "waiting"
                visible: running
            }

            Flow {
                anchors.right: parent.right
                spacing: 10

                CustomButton {
                    visible: root.st === "available"
                    text: "Güncelle"
                    variant: "primary"
                    onClicked: updateBridge.startUpdate()
                }
                CustomButton {
                    visible: root.st === "available"
                    text: "Bu Sürümü Atla"
                    variant: "secondary"
                    onClicked: updateBridge.skipVersion()
                }
                CustomButton {
                    visible: root.st === "waiting"
                    text: "Beklemeyi Bırak"
                    variant: "secondary"
                    onClicked: updateBridge.stopWaiting()
                }
                CustomButton {
                    visible: root.st === "blocked" || root.st === "error"
                    text: "Sürüm Sayfası"
                    variant: "secondary"
                    onClicked: updateBridge.openReleasePage()
                }
                CustomButton {
                    visible: root.st !== "downloading" && root.st !== "installing" && root.st !== "checking"
                    text: root.st === "available" ? "Sonra" : "Kapat"
                    variant: "ghost"
                    onClicked: updateBridge.closeDialog()
                }
            }
        }
    }
}
