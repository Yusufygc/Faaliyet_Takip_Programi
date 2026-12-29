// qml/modals/YearlyGoalModal.qml
import QtQuick
import QtQuick.Controls
import "../theme"
import "../components"

Rectangle {
    id: root

    anchors.fill: parent
    color: Theme.bgModalOverlay
    visible: opacity > 0
    opacity: 0
    z: 999

    property bool isEdit: false

    Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }

    function _categoryOptions() {
        return ["Tümü"].concat(settingsBridge.typesList || [])
    }

    function openAdd(defaultYear) {
        isEdit = false
        categoryCombo.model = _categoryOptions()
        categoryCombo.currentIndex = 0
        yearField.text = String(defaultYear || planBridge.goalsYear || new Date().getFullYear())
        targetField.text = "12"
        opacity = 1.0
        targetField.inputItem.forceActiveFocus()
    }

    function openEdit(category, year, targetCount) {
        isEdit = true
        var opts = _categoryOptions()
        categoryCombo.model = opts
        var idx = opts.indexOf(category)
        categoryCombo.currentIndex = idx >= 0 ? idx : 0
        yearField.text = String(year || planBridge.goalsYear)
        targetField.text = String(targetCount || 12)
        opacity = 1.0
        targetField.inputItem.forceActiveFocus()
    }

    function close() {
        opacity = 0.0
    }

    function save() {
        var yr = parseInt(yearField.text) || planBridge.goalsYear
        var tgt = parseInt(targetField.text) || 0
        var cat = categoryCombo.currentText || "Tümü"
        if (planBridge.saveYearlyGoal(yr, cat, tgt)) {
            root.close()
        }
    }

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

            // Başlık & Kapat
            Row {
                width: parent.width

                Column {
                    width: parent.width - 36
                    spacing: 4

                    Text {
                        text: root.isEdit ? "Yıllık Hedefi Düzenle" : "Yıllık Hedef Belirle"
                        font.pixelSize: Theme.fontLg
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.textPrimary
                    }

                    Text {
                        text: "İlerleme, faaliyet listenizden otomatik hesaplanır"
                        font.pixelSize: Theme.fontXs
                        font.family: Theme.fontFamily
                        color: Theme.textSecondary
                    }
                }

                Rectangle {
                    width: 32
                    height: 32
                    radius: Theme.radiusMd
                    color: closeHover.containsMouse ? Theme.bgCardElevated : "transparent"

                    Icon {
                        name: Icons.close
                        size: 12
                        color: closeHover.containsMouse ? Theme.textPrimary : Theme.textMuted
                        anchors.centerIn: parent
                    }

                    MouseArea {
                        id: closeHover
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.close()
                    }
                }
            }

            Rectangle {
                width: parent.width
                height: 1
                color: Theme.borderSubtle
            }

            // Kategori
            Column {
                width: parent.width
                spacing: 6

                Text {
                    text: "Kategori"
                    font.pixelSize: Theme.fontXs
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                }

                CustomComboBox {
                    id: categoryCombo
                    width: parent.width
                    enabled: !root.isEdit
                    opacity: enabled ? 1.0 : 0.7
                    model: ["Tümü"]
                }
            }

            // Yıl & Hedef Sayısı
            Row {
                width: parent.width
                spacing: 12

                Column {
                    width: (parent.width - 12) / 2
                    spacing: 6

                    Text {
                        text: "Yıl"
                        font.pixelSize: Theme.fontXs
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.textSecondary
                    }

                    CustomTextField {
                        id: yearField
                        width: parent.width
                        placeholderText: "2026"
                        icon: Icons.calendar
                        readOnly: root.isEdit
                        opacity: readOnly ? 0.7 : 1.0
                        clearable: !root.isEdit
                        validator: IntValidator { bottom: 2000; top: 2100 }
                    }
                }

                Column {
                    width: (parent.width - 12) / 2
                    spacing: 6

                    Text {
                        text: "Hedef Sayısı"
                        font.pixelSize: Theme.fontXs
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.textSecondary
                    }

                    CustomTextField {
                        id: targetField
                        width: parent.width
                        placeholderText: "Örn: 24"
                        icon: Icons.nav_plans
                        validator: IntValidator { bottom: 1; top: 9999 }
                        onAccepted: root.save()
                    }
                }
            }

            // Aksiyonlar
            Row {
                anchors.right: parent.right
                spacing: 10
                topPadding: 4

                CustomButton {
                    text: "İptal"
                    variant: "ghost"
                    onClicked: root.close()
                }

                CustomButton {
                    text: root.isEdit ? "Güncelle" : "Hedefi Kaydet"
                    icon: Icons.save
                    variant: "primary"
                    onClicked: root.save()
                }
            }
        }
    }

    MouseArea {
        anchors.fill: parent
        z: -1
        onClicked: root.close()
    }
}
