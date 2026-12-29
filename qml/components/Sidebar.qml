// qml/components/Sidebar.qml
import QtQuick
import QtQuick.Controls
import "../theme"

Rectangle {
    id: root

    property int activeIndex: 0
    property bool isCollapsed: false
    signal navigate(int index, string route)

    implicitWidth: isCollapsed ? 68 : 238
    implicitHeight: parent ? parent.height : 800
    color: Theme.bgSidebar
    border.width: 0
    clip: false // Tooltip'lerin taşabilmesi için

    Behavior on implicitWidth {
        NumberAnimation { duration: Theme.animNormal; easing.type: Easing.InOutQuad }
    }

    // Sağ kenar hairline ayırıcı
    Rectangle {
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        width: 1
        color: Theme.borderSubtle
        z: 10
    }

    readonly property var menuItems: [
        { "title": "Faaliyetler",   "icon": Icons.nav_list,     "route": "activities" },
        { "title": "İstatistikler", "icon": Icons.nav_stats,    "route": "stats" },
        { "title": "Listem",        "icon": Icons.nav_plans,    "route": "plans" },
        { "title": "Keşfet",        "icon": Icons.nav_discover, "route": "discover" },
        { "title": "Karşılaştır",   "icon": Icons.nav_compare,  "route": "compare" },
        { "title": "Ayarlar",       "icon": Icons.nav_settings, "route": "settings" }
    ]

    // --- 1. Üst Kısım: Hamburger Menü Butonu & Logo ---
    Item {
        id: headerArea
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: 76

        Row {
            anchors.left: parent.left
            anchors.leftMargin: root.isCollapsed ? 16 : 14
            anchors.verticalCenter: parent.verticalCenter
            spacing: 10

            // Hamburger Menü Aç/Kapat Butonu
            Rectangle {
                width: 34
                height: 34
                radius: Theme.radiusMd
                color: burgerHover.containsMouse ? Theme.bgCardElevated : "transparent"
                border.color: burgerHover.containsMouse ? Theme.borderSubtle : "transparent"
                border.width: 1
                anchors.verticalCenter: parent.verticalCenter

                Icon {
                    name: Icons.menu
                    size: 14
                    color: burgerHover.containsMouse ? Theme.textPrimary : Theme.textMuted
                    anchors.centerIn: parent
                }

                MouseArea {
                    id: burgerHover
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.isCollapsed = !root.isCollapsed
                }
            }

            // Logo & Başlık Alanı
            Row {
                spacing: 10
                anchors.verticalCenter: parent.verticalCenter
                opacity: root.isCollapsed ? 0.0 : 1.0
                visible: opacity > 0.01

                Behavior on opacity {
                    NumberAnimation { duration: Theme.animFast }
                }

                Image {
                    source: "../../assets/icons/app_logo.png"
                    width: 32
                    height: 32
                    sourceSize: Qt.size(64, 64)
                    smooth: true
                    mipmap: true
                    anchors.verticalCenter: parent.verticalCenter
                }

                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 1

                    Text {
                        text: "Faaliyet Takip"
                        font.pixelSize: Theme.fontSm + 1
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.textPrimary
                    }

                    Text {
                        text: "Kişisel Arşiv"
                        font.pixelSize: Theme.fontXs - 1
                        font.family: Theme.fontFamily
                        color: Theme.textMuted
                    }
                }
            }
        }

        // Alt Hairline Çizgi
        Rectangle {
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: root.isCollapsed ? 10 : 14
            anchors.rightMargin: root.isCollapsed ? 10 : 14
            height: 1
            color: Theme.borderSubtle
        }
    }

    // --- 2. Menü Butonları Listesi ---
    ListView {
        id: menuList
        anchors.top: headerArea.bottom
        anchors.bottom: footerArea.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.topMargin: 14
        anchors.bottomMargin: 14
        clip: false
        model: root.menuItems
        spacing: 4

        delegate: Rectangle {
            id: navItem
            width: root.isCollapsed ? 44 : (menuList.width - 20)
            height: 38
            anchors.horizontalCenter: parent.horizontalCenter
            radius: Theme.radiusMd

            property bool isSelected: root.activeIndex === index

            color: isSelected ? Theme.bgCardElevated : (itemMouse.containsMouse ? Qt.rgba(Theme.bgCardElevated.r, Theme.bgCardElevated.g, Theme.bgCardElevated.b, 0.55) : "transparent")
            border.color: isSelected ? Theme.borderSubtle : "transparent"
            border.width: isSelected ? 1 : 0

            Behavior on color { ColorAnimation { duration: Theme.animFast } }
            Behavior on width { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.InOutQuad } }

            // Sol İnce Aktif Çizgi
            Rectangle {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                height: 18
                width: 2
                radius: 1
                color: Theme.primary
                visible: navItem.isSelected && !root.isCollapsed
            }

            // İkon + Başlık Düzeni
            Item {
                anchors.fill: parent

                Icon {
                    name: modelData.icon
                    size: 14
                    color: navItem.isSelected ? Theme.primaryLight : (itemMouse.containsMouse ? Theme.textPrimary : Theme.textMuted)
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.left: root.isCollapsed ? undefined : parent.left
                    anchors.leftMargin: root.isCollapsed ? 0 : 14
                    anchors.horizontalCenter: root.isCollapsed ? parent.horizontalCenter : undefined
                }

                Text {
                    text: modelData.title
                    font.pixelSize: Theme.fontSm
                    font.weight: navItem.isSelected ? Font.DemiBold : Font.Normal
                    font.family: Theme.fontFamily
                    color: navItem.isSelected ? Theme.textPrimary : (itemMouse.containsMouse ? Theme.textPrimary : Theme.textSecondary)
                    anchors.left: parent.left
                    anchors.leftMargin: 40
                    anchors.verticalCenter: parent.verticalCenter
                    opacity: root.isCollapsed ? 0.0 : 1.0
                    visible: opacity > 0.01

                    Behavior on opacity {
                        NumberAnimation { duration: Theme.animFast }
                    }
                }
            }

            MouseArea {
                id: itemMouse
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    root.activeIndex = index
                    root.navigate(index, modelData.route)
                }
            }

            // Daraltılmış Modda Floating Hover Tooltip
            Rectangle {
                id: floatingTooltip
                visible: root.isCollapsed && itemMouse.containsMouse
                anchors.left: parent.right
                anchors.leftMargin: 12
                anchors.verticalCenter: parent.verticalCenter
                width: tooltipText.implicitWidth + 20
                height: 30
                radius: Theme.radiusSm
                color: Theme.bgCardElevated
                border.color: Theme.borderLight
                border.width: 1
                z: 1000

                Text {
                    id: tooltipText
                    anchors.centerIn: parent
                    text: modelData.title
                    font.pixelSize: Theme.fontXs + 1
                    font.weight: Font.Medium
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                }
            }
        }
    }

    // --- 3. Alt Bilgi (Tema Değiştirici & Sürüm) ---
    Rectangle {
        id: footerArea
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        height: 82
        color: "transparent"

        Rectangle {
            id: footerSeparator
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: root.isCollapsed ? 10 : 14
            anchors.rightMargin: root.isCollapsed ? 10 : 14
            height: 1
            color: Theme.borderSubtle
        }

        Column {
            anchors.top: footerSeparator.bottom
            anchors.topMargin: 12
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 8

            ThemeToggle {
                isCollapsed: root.isCollapsed
                anchors.horizontalCenter: parent.horizontalCenter
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "v" + appBridge.appVersion
                font.pixelSize: Theme.fontXs - 1
                font.family: Theme.fontFamily
                color: Theme.textMuted
            }
        }
    }
}
