// qml/components/DiscoverFilterPopover.qml
// Keşfet katalog filtreleri: Türler (VE/VEYA), Yıl/Onluk, En Düşük Puan, TR, Anime, Platform.
import QtQuick
import QtQuick.Controls
import "../theme"

Popup {
    id: popup

    width: 448
    padding: 18
    modal: false
    focus: true
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

    function toggleGenre(name) {
        var list = discoverBridge.activeGenres.slice()
        var idx = list.indexOf(name)
        if (idx >= 0) list.splice(idx, 1)
        else list.push(name)
        discoverBridge.setGenres(list)
    }

    background: Rectangle {
        color: Theme.bgSidebar
        border.color: Theme.borderLight
        border.width: 1
        radius: Theme.radiusLg
    }

    contentItem: Column {
        spacing: 14
        width: popup.width - 2 * popup.padding

        // Başlık
        Row {
            width: parent.width

            Row {
                spacing: 8
                width: parent.width - 28
                anchors.verticalCenter: parent.verticalCenter

                Icon {
                    name: Icons.sliders
                    size: 13
                    color: Theme.primaryLight
                    anchors.verticalCenter: parent.verticalCenter
                }

                Text {
                    text: "Filtreler"
                    font.pixelSize: Theme.fontMd
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                    anchors.verticalCenter: parent.verticalCenter
                }
            }

            Rectangle {
                width: 26
                height: 26
                radius: 13
                color: closeMouse.containsMouse ? Theme.bgCardElevated : "transparent"

                Icon {
                    name: Icons.close
                    size: 11
                    color: closeMouse.containsMouse ? Theme.textPrimary : Theme.textSecondary
                    anchors.centerIn: parent
                }

                MouseArea {
                    id: closeMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: popup.close()
                }
            }
        }

        Rectangle { width: parent.width; height: 1; color: Theme.borderSubtle }

        // 1. Türler
        Column {
            width: parent.width
            spacing: 8

            Row {
                width: parent.width

                Text {
                    text: "Türler"
                    font.pixelSize: Theme.fontSm
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                    width: parent.width - modeRow.implicitWidth
                    anchors.verticalCenter: parent.verticalCenter
                }

                Row {
                    id: modeRow
                    spacing: 4
                    anchors.verticalCenter: parent.verticalCenter

                    Repeater {
                        model: [
                            { "key": "all", "name": "Hepsi (VE)" },
                            { "key": "any", "name": "Biri (VEYA)" }
                        ]

                        Rectangle {
                            readonly property bool on: discoverBridge.genreMode === modelData.key
                            height: 24
                            implicitWidth: modeTxt.implicitWidth + 14
                            radius: Theme.radiusSm
                            color: on ? Theme.primaryGlow : "transparent"
                            border.color: on ? Theme.primary : Theme.borderSubtle
                            border.width: 1

                            Text {
                                id: modeTxt
                                anchors.centerIn: parent
                                text: modelData.name
                                font.pixelSize: Theme.fontXs - 1
                                font.weight: parent.on ? Font.DemiBold : Font.Normal
                                font.family: Theme.fontFamily
                                color: parent.on ? Theme.primaryLight : Theme.textSecondary
                            }

                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: discoverBridge.setGenreMode(modelData.key)
                            }
                        }
                    }
                }
            }

            Flow {
                width: parent.width
                spacing: 6

                Repeater {
                    model: discoverBridge.availableGenres

                    Rectangle {
                        readonly property bool on: discoverBridge.activeGenres.indexOf(modelData) >= 0
                        height: 28
                        implicitWidth: gTxt.implicitWidth + 18
                        radius: 14
                        color: on ? Theme.primary : (gMouse.containsMouse ? Theme.bgCardElevated : Theme.bgCard)
                        border.color: on ? Theme.primary : Theme.borderSubtle
                        border.width: 1

                        Text {
                            id: gTxt
                            anchors.centerIn: parent
                            text: modelData
                            font.pixelSize: Theme.fontXs
                            font.weight: parent.on ? Font.DemiBold : Font.Normal
                            font.family: Theme.fontFamily
                            color: parent.on ? Theme.textOnFilled(Theme.primary) : Theme.textSecondary
                        }

                        MouseArea {
                            id: gMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: popup.toggleGenre(modelData)
                        }
                    }
                }
            }
        }

        // 2. Yıl / Onluk
        Column {
            width: parent.width
            spacing: 6
            opacity: discoverBridge.yearFilterEnabled ? 1.0 : 0.45

            Row {
                spacing: 8

                Text {
                    text: "Yıl Aralığı"
                    font.pixelSize: Theme.fontSm
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                    anchors.verticalCenter: parent.verticalCenter
                }

                Text {
                    visible: !discoverBridge.yearFilterEnabled
                    text: "(Bu dönemde otomatik belirlenir)"
                    font.pixelSize: Theme.fontXs - 1
                    font.family: Theme.fontFamily
                    color: Theme.textMuted
                    anchors.verticalCenter: parent.verticalCenter
                }
            }

            Flow {
                width: parent.width
                spacing: 6
                enabled: discoverBridge.yearFilterEnabled

                Repeater {
                    model: discoverBridge.decades

                    Rectangle {
                        readonly property bool on: discoverBridge.decade === modelData
                        height: 28
                        implicitWidth: dTxt.implicitWidth + 16
                        radius: Theme.radiusSm
                        color: on ? Theme.bgCardElevated : "transparent"
                        border.color: on ? Theme.primary : Theme.borderSubtle
                        border.width: 1

                        Text {
                            id: dTxt
                            anchors.centerIn: parent
                            text: modelData
                            font.pixelSize: Theme.fontXs
                            font.weight: parent.on ? Font.DemiBold : Font.Normal
                            font.family: Theme.fontFamily
                            color: parent.on ? Theme.primaryLight : Theme.textSecondary
                        }

                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: discoverBridge.setDecade(modelData)
                        }
                    }
                }
            }
        }

        // 3. En Düşük Puan
        Column {
            width: parent.width
            spacing: 6

            Text {
                text: "En Düşük Puan"
                font.pixelSize: Theme.fontSm
                font.weight: Font.DemiBold
                font.family: Theme.fontFamily
                color: Theme.textPrimary
            }

            Row {
                spacing: 6

                Repeater {
                    model: [
                        { "value": 0, "label": "Hepsi" },
                        { "value": 6, "label": "6+" },
                        { "value": 7, "label": "7+" },
                        { "value": 8, "label": "8+" }
                    ]

                    Rectangle {
                        readonly property bool on: discoverBridge.minRating === modelData.value
                        width: 78
                        height: 30
                        radius: Theme.radiusSm
                        color: on ? Theme.bgCardElevated : Theme.bgCard
                        border.color: on ? Theme.primary : Theme.borderSubtle
                        border.width: 1

                        Text {
                            anchors.centerIn: parent
                            text: modelData.label
                            font.pixelSize: Theme.fontXs
                            font.weight: parent.on ? Font.DemiBold : Font.Normal
                            font.family: Theme.fontFamily
                            color: parent.on ? Theme.primaryLight : Theme.textSecondary
                        }

                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: discoverBridge.setMinRating(modelData.value)
                        }
                    }
                }
            }
        }

        // 4. Bölge / Platform / Anime
        Column {
            width: parent.width
            spacing: 8

            Row {
                spacing: 18

                CustomCheckBox {
                    id: trPopCheck
                    visible: discoverBridge.activeCategory !== "Oyun"
                    text: "TR Türkçe Yapımlar"
                    onToggled: function(isChecked) { discoverBridge.setTurkishOnly(isChecked) }
                }

                Binding { target: trPopCheck; property: "checked"; value: discoverBridge.isTurkish }

                CustomCheckBox {
                    id: animePopCheck
                    visible: discoverBridge.activeCategory === "Film" || discoverBridge.activeCategory === "Dizi"
                    text: "Anime"
                    onToggled: function(isChecked) { discoverBridge.setAnime(isChecked) }
                }

                Binding { target: animePopCheck; property: "checked"; value: discoverBridge.anime }
            }

            Column {
                visible: discoverBridge.activeCategory === "Oyun"
                width: parent.width
                spacing: 6

                Text {
                    text: "Platform"
                    font.pixelSize: Theme.fontSm
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                }

                Flow {
                    width: parent.width
                    spacing: 6

                    Repeater {
                        model: discoverBridge.platforms

                        Rectangle {
                            readonly property bool on: discoverBridge.platform === modelData
                            height: 28
                            implicitWidth: pTxt.implicitWidth + 16
                            radius: Theme.radiusSm
                            color: on ? Theme.bgCardElevated : "transparent"
                            border.color: on ? Theme.primary : Theme.borderSubtle
                            border.width: 1

                            Text {
                                id: pTxt
                                anchors.centerIn: parent
                                text: modelData
                                font.pixelSize: Theme.fontXs
                                font.weight: parent.on ? Font.DemiBold : Font.Normal
                                font.family: Theme.fontFamily
                                color: parent.on ? Theme.primaryLight : Theme.textSecondary
                            }

                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: discoverBridge.setPlatform(modelData)
                            }
                        }
                    }
                }
            }
        }

        Rectangle { width: parent.width; height: 1; color: Theme.borderSubtle }

        // Alt çubuk
        Item {
            width: parent.width
            height: 36

            CustomButton {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                text: "Filtreleri Sıfırla"
                variant: "ghost"
                enabled: discoverBridge.activeFilterCount > 0
                onClicked: discoverBridge.clearAllFilters()
            }

            CustomButton {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                text: "Tamam"
                variant: "primary"
                onClicked: popup.close()
            }
        }
    }
}
