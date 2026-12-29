// qml/views/SettingsView.qml
import QtQuick
import QtQuick.Controls
import "../theme"
import "../components"

Rectangle {
    id: root

    color: Theme.bgApp

    // Keyring sorgusu açılışta değil, sayfa ilk oluşturulunca yapılır.
    Component.onCompleted: settingsBridge.loadApiKeys()

    ScrollView {
        anchors.fill: parent
        contentWidth: availableWidth
        clip: true

        Column {
            width: parent.width - 56
            anchors.horizontalCenter: parent.horizontalCenter
            topPadding: 28
            bottomPadding: 36
            spacing: 20

            // --- 1. Başlık ---
            Column {
                spacing: 4

                Text {
                    text: "Uygulama Ayarları"
                    font.pixelSize: Theme.fontTitle
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                }

                Text {
                    text: "Özel faaliyet kategorilerinizi, API anahtarlarınızı ve uygulama tercihlerinizi yönetin"
                    font.pixelSize: Theme.fontSm
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                }
            }

            // --- 2. Üst Satır: Tür Yönetimi + API Anahtarları (yan yana) ---
            Row {
                width: parent.width
                spacing: 20

                // Faaliyet Türleri Yönetimi
                Rectangle {
                    width: (parent.width - 20) / 2
                    height: Math.max(typesCol.implicitHeight, apiCol.implicitHeight) + 36
                    radius: Theme.radiusLg
                    color: Theme.bgCard
                    border.color: Theme.borderSubtle
                    border.width: 1

                    Column {
                        id: typesCol
                        anchors.fill: parent
                        anchors.margins: 18
                        spacing: 12

                        Row {
                            spacing: 8
                            Icon {
                                name: Icons.folder
                                size: 14
                                color: Theme.textSecondary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                            Text {
                                text: "Tür Yönetimi"
                                font.pixelSize: Theme.fontMd + 1
                                font.weight: Font.DemiBold
                                font.family: Theme.fontFamily
                                color: Theme.textPrimary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        Text {
                            width: parent.width
                            text: "Faaliyetlerinizi gruplamak için özel kategoriler ekleyebilirsiniz."
                            font.pixelSize: Theme.fontXs + 1
                            font.family: Theme.fontFamily
                            color: Theme.textSecondary
                            wrapMode: Text.WordWrap
                        }

                        // Yeni Tür Ekleme Formu
                        Row {
                            width: parent.width
                            spacing: 8

                            CustomTextField {
                                id: newTypeInput
                                width: parent.width - addTypeBtn.implicitWidth - 8
                                placeholderText: "Yeni tür adı..."
                                icon: Icons.add
                                onAccepted: addTypeBtn.clicked()
                            }

                            CustomButton {
                                id: addTypeBtn
                                text: "Ekle"
                                icon: Icons.add
                                variant: "primary"
                                onClicked: {
                                    var val = newTypeInput.text.trim()
                                    if (val) {
                                        settingsBridge.addType(val)
                                        newTypeInput.text = ""
                                        activityBridge.syncTypes()
                                    }
                                }
                            }
                        }

                        // Mevcut Tür Rozetleri
                        Flow {
                            width: parent.width
                            spacing: 8

                            Repeater {
                                model: settingsBridge.typesList

                                Rectangle {
                                    height: 30
                                    implicitWidth: typeBadgeRow.implicitWidth + 16
                                    radius: Theme.radiusSm
                                    color: Theme.bgInput
                                    border.color: Theme.borderSubtle
                                    border.width: 1

                                    Row {
                                        id: typeBadgeRow
                                        anchors.centerIn: parent
                                        spacing: 8

                                        Row {
                                            spacing: 6
                                            anchors.verticalCenter: parent.verticalCenter

                                            Rectangle {
                                                width: 6
                                                height: 6
                                                radius: 3
                                                color: Theme.categoryColor(modelData)
                                                anchors.verticalCenter: parent.verticalCenter
                                            }

                                            Text {
                                                text: modelData
                                                font.pixelSize: Theme.fontXs + 1
                                                font.weight: Font.Medium
                                                font.family: Theme.fontFamily
                                                color: Theme.textPrimary
                                                anchors.verticalCenter: parent.verticalCenter
                                            }
                                        }

                                        Item {
                                            width: 14
                                            height: 14
                                            anchors.verticalCenter: parent.verticalCenter

                                            Icon {
                                                name: Icons.close
                                                size: 9
                                                color: delTypeHover.containsMouse ? Theme.dangerText : Theme.textMuted
                                                anchors.centerIn: parent
                                            }

                                            MouseArea {
                                                id: delTypeHover
                                                anchors.fill: parent
                                                anchors.margins: -4
                                                hoverEnabled: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: {
                                                    settingsBridge.deleteType(modelData)
                                                    activityBridge.syncTypes()
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // Harici API Anahtarları (Keyring)
                Rectangle {
                    width: (parent.width - 20) / 2
                    height: Math.max(typesCol.implicitHeight, apiCol.implicitHeight) + 36
                    radius: Theme.radiusLg
                    color: Theme.bgCard
                    border.color: Theme.borderSubtle
                    border.width: 1

                    Column {
                        id: apiCol
                        anchors.fill: parent
                        anchors.margins: 18
                        spacing: 14

                        Row {
                            spacing: 8
                            Icon {
                                name: Icons.key
                                size: 14
                                color: Theme.textSecondary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                            Text {
                                text: "API Anahtarları"
                                font.pixelSize: Theme.fontMd + 1
                                font.weight: Font.DemiBold
                                font.family: Theme.fontFamily
                                color: Theme.textPrimary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        Text {
                            width: parent.width
                            text: "Anahtarlarınız işletim sistemi kasasında (Keyring) şifreli saklanır."
                            font.pixelSize: Theme.fontXs + 1
                            font.family: Theme.fontFamily
                            color: Theme.textSecondary
                            wrapMode: Text.WordWrap
                        }

                        // 1. TMDB API Key
                        Column {
                            width: parent.width
                            spacing: 6

                            Row {
                                spacing: 8
                                Text {
                                    text: "TMDB — Film & Dizi"
                                    font.pixelSize: Theme.fontSm
                                    font.weight: Font.Medium
                                    font.family: Theme.fontFamily
                                    color: Theme.textPrimary
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                                Badge {
                                    visible: settingsBridge.hasTmdbKey
                                    text: "Kayıtlı"
                                    badgeColor: Theme.success
                                    dotColor: Theme.success
                                }
                            }

                            Row {
                                width: parent.width
                                spacing: 8

                                CustomTextField {
                                    id: tmdbInput
                                    width: parent.width - tmdbSaveBtn.implicitWidth - 8
                                    echoMode: TextInput.Password
                                    placeholderText: settingsBridge.hasTmdbKey ? "•••••••• (Değiştirmek için yeni anahtar girin)" : "TMDB API Key..."
                                    icon: Icons.film
                                }

                                CustomButton {
                                    id: tmdbSaveBtn
                                    text: "Kaydet"
                                    icon: Icons.save
                                    variant: "primary"
                                    onClicked: {
                                        if (tmdbInput.text.length > 0) {
                                            settingsBridge.saveApiKey("tmdb", tmdbInput.text)
                                            tmdbInput.text = ""
                                        }
                                    }
                                }
                            }
                        }

                        // 2. RAWG API Key
                        Column {
                            width: parent.width
                            spacing: 6

                            Row {
                                spacing: 8
                                Text {
                                    text: "RAWG — Video Oyunları"
                                    font.pixelSize: Theme.fontSm
                                    font.weight: Font.Medium
                                    font.family: Theme.fontFamily
                                    color: Theme.textPrimary
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                                Badge {
                                    visible: settingsBridge.hasRawgKey
                                    text: "Kayıtlı"
                                    badgeColor: Theme.success
                                    dotColor: Theme.success
                                }
                            }

                            Row {
                                width: parent.width
                                spacing: 8

                                CustomTextField {
                                    id: rawgInput
                                    width: parent.width - rawgSaveBtn.implicitWidth - 8
                                    echoMode: TextInput.Password
                                    placeholderText: settingsBridge.hasRawgKey ? "•••••••• (Değiştirmek için yeni anahtar girin)" : "RAWG API Key..."
                                    icon: Icons.game
                                }

                                CustomButton {
                                    id: rawgSaveBtn
                                    text: "Kaydet"
                                    icon: Icons.save
                                    variant: "primary"
                                    onClicked: {
                                        if (rawgInput.text.length > 0) {
                                            settingsBridge.saveApiKey("rawg", rawgInput.text)
                                            rawgInput.text = ""
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // --- 3. Alt Satır: Güncellemeler + Gizlenen Öneriler (dengeli 2 sütun) ---
            Row {
                width: parent.width
                spacing: 20

                // Güncellemeler
                Rectangle {
                    width: (parent.width - 20) / 2
                    height: Math.max(updateCol.implicitHeight, hiddenCol.implicitHeight) + 36
                    radius: Theme.radiusLg
                    color: Theme.bgCard
                    border.color: Theme.borderSubtle
                    border.width: 1

                    Column {
                        id: updateCol
                        anchors.fill: parent
                        anchors.margins: 18
                        spacing: 12

                        Row {
                            spacing: 8
                            Icon {
                                name: Icons.refresh
                                size: 14
                                color: Theme.textSecondary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                            Text {
                                text: "Güncellemeler"
                                font.pixelSize: Theme.fontMd + 1
                                font.weight: Font.DemiBold
                                font.family: Theme.fontFamily
                                color: Theme.textPrimary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        Text {
                            width: parent.width
                            text: updateBridge.statusLine
                            font.pixelSize: Theme.fontSm
                            font.family: Theme.fontFamily
                            color: Theme.textSecondary
                            wrapMode: Text.WordWrap
                        }

                        Row {
                            spacing: 16

                            CustomButton {
                                text: "Şimdi Denetle"
                                icon: Icons.refresh
                                variant: "secondary"
                                busy: updateBridge.busy
                                enabled: !updateBridge.busy
                                onClicked: updateBridge.checkNow()
                            }

                            CustomCheckBox {
                                anchors.verticalCenter: parent.verticalCenter
                                text: "Açılışta yeni sürümü denetle"
                                checked: updateBridge.checkOnStartup
                                onToggled: function(isChecked) { updateBridge.setCheckOnStartup(isChecked) }
                            }
                        }
                    }
                }

                // Keşfet Tercihleri (gizlenenler + yetişkin içerik)
                Rectangle {
                    width: (parent.width - 20) / 2
                    height: Math.max(updateCol.implicitHeight, hiddenCol.implicitHeight) + 36
                    radius: Theme.radiusLg
                    color: Theme.bgCard
                    border.color: Theme.borderSubtle
                    border.width: 1

                    Column {
                        id: hiddenCol
                        anchors.fill: parent
                        anchors.margins: 18
                        spacing: 12

                        Row {
                            spacing: 8
                            Icon {
                                name: Icons.sliders
                                size: 14
                                color: Theme.textSecondary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                            Text {
                                text: "Keşfet Tercihleri"
                                font.pixelSize: Theme.fontMd + 1
                                font.weight: Font.DemiBold
                                font.family: Theme.fontFamily
                                color: Theme.textPrimary
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }

                        Text {
                            width: parent.width
                            text: discoverBridge.hiddenCount > 0
                                ? ("Keşfet'te \"İlgilenmiyorum\" dediğin " + discoverBridge.hiddenCount + " içerik öneri listelerinde gösterilmiyor.")
                                : "Keşfet'te \"İlgilenmiyorum\" dediğin içerik yok."
                            font.pixelSize: Theme.fontSm
                            font.family: Theme.fontFamily
                            color: Theme.textSecondary
                            wrapMode: Text.WordWrap
                        }

                        CustomButton {
                            text: "Tümünü Yeniden Göster"
                            icon: Icons.refresh
                            variant: "secondary"
                            enabled: discoverBridge.hiddenCount > 0
                            onClicked: discoverBridge.clearHidden()
                        }

                        Rectangle {
                            width: parent.width
                            height: 1
                            color: Theme.borderSubtle
                        }

                        CustomCheckBox {
                            id: adultSettingsCheck
                            text: "+18 yetişkin içerikleri göster"
                            onToggled: function(isChecked) {
                                if (isChecked) {
                                    adultSettingsCheck.checked = false
                                    adultConfirm.open()
                                } else {
                                    discoverBridge.setShowAdult(false)
                                }
                            }
                        }

                        Binding {
                            target: adultSettingsCheck
                            property: "checked"
                            value: discoverBridge.showAdult
                        }
                    }
                }
            }
        }
    }

    ConfirmationModal {
        id: adultConfirm
        title: "Yetişkin İçerik"
        message: "+18 içerik açılırsa Keşfet'te yetişkinlere yönelik içerikler de listelenebilir. Göstermek istiyor musunuz?"
        confirmText: "Göster"
        cancelText: "Vazgeç"
        isDanger: false
        onConfirmed: discoverBridge.setShowAdult(true)
    }
}
