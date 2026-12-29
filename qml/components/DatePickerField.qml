// qml/components/DatePickerField.qml
// YYYY-MM-DD metin girişi + açılır mini Türkçe takvim seçici (Pazartesi başlangıçlı).
import QtQuick
import QtQuick.Controls
import "../theme"

Rectangle {
    id: root

    property alias text: input.text
    property alias placeholderText: input.placeholderText
    property bool hasError: false

    signal dateSelected(string isoDate)

    property int viewYear: new Date().getFullYear()
    property int viewMonth: new Date().getMonth()    // 0..11
    property var calendarCells: []

    readonly property var monthNames: [
        "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
        "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"
    ]
    readonly property var dayHeaders: ["Pt", "Sa", "Ça", "Pe", "Cu", "Ct", "Pz"]

    implicitWidth: 180
    implicitHeight: 38
    radius: Theme.radiusMd
    color: Theme.bgInput
    border.color: hasError
        ? Theme.danger
        : ((input.activeFocus || calendarPopup.visible) ? Theme.borderFocus : Theme.borderSubtle)
    border.width: 1

    Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

    function pad2(n) {
        return n < 10 ? "0" + n : String(n)
    }

    function formatIso(d) {
        return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate())
    }

    function parseIso(str) {
        var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec((str || "").trim())
        if (!m) return null
        var y = parseInt(m[1], 10)
        var mo = parseInt(m[2], 10) - 1
        var da = parseInt(m[3], 10)
        var dt = new Date(y, mo, da)
        if (dt.getFullYear() !== y || dt.getMonth() !== mo || dt.getDate() !== da)
            return null
        return dt
    }

    function todayIso() {
        return formatIso(new Date())
    }

    function yesterdayIso() {
        var d = new Date()
        d.setDate(d.getDate() - 1)
        return formatIso(d)
    }

    function rebuildCells() {
        var first = new Date(viewYear, viewMonth, 1)
        // JS: 0=Pazar, 1=Pazartesi -> Pazartesi=0 .. Pazar=6
        var offset = (first.getDay() + 6) % 7
        var start = new Date(viewYear, viewMonth, 1 - offset)
        var todayStr = todayIso()
        var selStr = (root.text || "").trim()
        var cells = []
        for (var i = 0; i < 42; i++) {
            var cur = new Date(start.getFullYear(), start.getMonth(), start.getDate() + i)
            var iso = formatIso(cur)
            cells.push({
                day: cur.getDate(),
                iso: iso,
                inMonth: cur.getMonth() === viewMonth,
                isToday: iso === todayStr,
                isSelected: iso === selStr
            })
        }
        calendarCells = cells
    }

    function closeCalendar() {
        calendarPopup.close()
    }

    onVisibleChanged: {
        if (!visible) calendarPopup.close()
    }

    function openCalendar() {
        var parsed = parseIso(root.text)
        if (parsed) {
            viewYear = parsed.getFullYear()
            viewMonth = parsed.getMonth()
        } else {
            var now = new Date()
            viewYear = now.getFullYear()
            viewMonth = now.getMonth()
        }
        rebuildCells()
        calendarPopup.open()
    }

    function stepMonth(delta) {
        var m = viewMonth + delta
        if (m < 0) {
            viewMonth = 11
            viewYear -= 1
        } else if (m > 11) {
            viewMonth = 0
            viewYear += 1
        } else {
            viewMonth = m
        }
        rebuildCells()
    }

    function pickDate(iso) {
        root.text = iso
        root.dateSelected(iso)
        calendarPopup.close()
    }

    // Sol metin girişi (elle YYYY-MM-DD yazımı korunur)
    TextField {
        id: input
        anchors.left: parent.left
        anchors.leftMargin: 12
        anchors.right: calBtn.left
        anchors.rightMargin: 4
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        verticalAlignment: TextInput.AlignVCenter
        placeholderText: "YYYY-MM-DD"
        placeholderTextColor: Theme.textMuted
        color: Theme.textPrimary
        font.pixelSize: Theme.fontSm
        font.family: Theme.fontFamily
        selectByMouse: true
        selectionColor: Theme.primaryGlow
        selectedTextColor: Theme.textPrimary
        background: Item {}
        onTextEdited: root.dateSelected(text)
    }

    // Sağ takvim popup tetikleyicisi
    Rectangle {
        id: calBtn
        width: 30
        height: 28
        radius: Theme.radiusSm
        anchors.right: parent.right
        anchors.rightMargin: 5
        anchors.verticalCenter: parent.verticalCenter
        color: (calMouse.containsMouse || calendarPopup.visible) ? Theme.primaryGlow : "transparent"

        Icon {
            name: Icons.calendar
            size: 13
            color: (calMouse.containsMouse || calendarPopup.visible) ? Theme.primaryLight : Theme.textSecondary
            anchors.centerIn: parent
        }

        MouseArea {
            id: calMouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: calendarPopup.visible ? calendarPopup.close() : root.openCalendar()
        }
    }

    // Mini Takvim Popup'ı
    Popup {
        id: calendarPopup
        y: root.height + 6
        x: Math.min(0, root.width - width)
        width: 268
        padding: 12
        focus: true
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

        background: Rectangle {
            color: Theme.bgSidebar
            border.color: Theme.borderLight
            border.width: 1
            radius: Theme.radiusLg
        }

        contentItem: Column {
            width: calendarPopup.width - 2 * calendarPopup.padding
            spacing: 10

            // Ay / Yıl başlığı + Oklar
            Item {
                width: parent.width
                height: 28

                Rectangle {
                    width: 26
                    height: 26
                    radius: Theme.radiusSm
                    anchors.left: parent.left
                    anchors.verticalCenter: parent.verticalCenter
                    color: prevMouse.containsMouse ? Theme.bgCardElevated : "transparent"

                    Icon {
                        name: Icons.chevron_left
                        size: 10
                        color: prevMouse.containsMouse ? Theme.textPrimary : Theme.textSecondary
                        anchors.centerIn: parent
                    }

                    MouseArea {
                        id: prevMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.stepMonth(-1)
                    }
                }

                Text {
                    anchors.centerIn: parent
                    text: root.monthNames[root.viewMonth] + " " + root.viewYear
                    font.pixelSize: Theme.fontSm
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textPrimary
                }

                Rectangle {
                    width: 26
                    height: 26
                    radius: Theme.radiusSm
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    color: nextMouse.containsMouse ? Theme.bgCardElevated : "transparent"

                    Icon {
                        name: Icons.chevron_right
                        size: 10
                        color: nextMouse.containsMouse ? Theme.textPrimary : Theme.textSecondary
                        anchors.centerIn: parent
                    }

                    MouseArea {
                        id: nextMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.stepMonth(1)
                    }
                }
            }

            // Hafta günleri başlığı
            Row {
                width: parent.width
                Repeater {
                    model: root.dayHeaders
                    Item {
                        width: (calendarPopup.width - 2 * calendarPopup.padding) / 7
                        height: 20
                        Text {
                            anchors.centerIn: parent
                            text: modelData
                            font.pixelSize: 10
                            font.weight: Font.DemiBold
                            font.family: Theme.fontFamily
                            color: Theme.textMuted
                        }
                    }
                }
            }

            // 7 x 6 Gün Grid'i
            Grid {
                width: parent.width
                columns: 7
                rowSpacing: 2

                Repeater {
                    model: root.calendarCells

                    Item {
                        width: (calendarPopup.width - 2 * calendarPopup.padding) / 7
                        height: 30

                        Rectangle {
                            width: 28
                            height: 28
                            radius: Theme.radiusSm
                            anchors.centerIn: parent
                            color: modelData.isSelected
                                ? Theme.primary
                                : (dayMouse.containsMouse ? Theme.bgCardElevated : "transparent")
                            border.color: (!modelData.isSelected && modelData.isToday) ? Theme.primaryLight : "transparent"
                            border.width: (!modelData.isSelected && modelData.isToday) ? 1 : 0

                            Text {
                                anchors.centerIn: parent
                                text: modelData.day
                                font.pixelSize: Theme.fontXs
                                font.weight: (modelData.isSelected || modelData.isToday) ? Font.DemiBold : Font.Normal
                                font.family: Theme.fontFamily
                                color: modelData.isSelected
                                    ? Theme.textOnFilled(Theme.primary)
                                    : (modelData.inMonth ? Theme.textPrimary : Theme.textMuted)
                                opacity: modelData.inMonth || modelData.isSelected ? 1.0 : 0.4
                            }
                        }

                        MouseArea {
                            id: dayMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.pickDate(modelData.iso)
                        }
                    }
                }
            }

            Rectangle { width: parent.width; height: 1; color: Theme.borderSubtle }

            // Hızlı Seçim Alt Barı: Bugün / Dün
            Row {
                spacing: 8
                anchors.right: parent.right

                Rectangle {
                    height: 26
                    implicitWidth: yestTxt.implicitWidth + 16
                    radius: Theme.radiusSm
                    color: yestMouse.containsMouse ? Theme.bgCardElevated : "transparent"
                    border.color: Theme.borderSubtle
                    border.width: 1

                    Text {
                        id: yestTxt
                        anchors.centerIn: parent
                        text: "Dün"
                        font.pixelSize: Theme.fontXs
                        font.family: Theme.fontFamily
                        color: Theme.textSecondary
                    }

                    MouseArea {
                        id: yestMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.pickDate(root.yesterdayIso())
                    }
                }

                Rectangle {
                    height: 26
                    implicitWidth: todTxt.implicitWidth + 16
                    radius: Theme.radiusSm
                    color: todMouse.containsMouse ? Theme.primaryGlow : "transparent"
                    border.color: Theme.primary
                    border.width: 1

                    Text {
                        id: todTxt
                        anchors.centerIn: parent
                        text: "Bugün"
                        font.pixelSize: Theme.fontXs
                        font.weight: Font.Medium
                        font.family: Theme.fontFamily
                        color: Theme.primaryLight
                    }

                    MouseArea {
                        id: todMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.pickDate(root.todayIso())
                    }
                }
            }
        }
    }
}
