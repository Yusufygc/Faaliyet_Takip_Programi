// qml/modals/ActivityFormModal.qml
import QtQuick
import QtQuick.Controls
import "../theme"
import "../components"

Rectangle {
    id: root

    property bool isEdit: false
    property int editId: 0
    property bool isOpen: false
    property bool isRangeMode: false
    property string currentTypeName: "Film"

    readonly property var selectableTypes: activityBridge.availableTypes.filter(function(t) { return t !== "Hepsi" })
    readonly property string startDateStr: dateField.text.trim()
    readonly property string endDateStr: endDateField.text.trim()
    readonly property var rangeInfo: computeRangeInfo(startDateStr, endDateStr, isRangeMode)
    readonly property bool isInvalidRange: rangeInfo.invalid

    signal saved(bool success, string message)

    anchors.fill: parent
    color: Theme.bgModalOverlay
    visible: isOpen || opacity > 0
    opacity: 0
    z: 999

    Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }

    function pad2(n) {
        return n < 10 ? "0" + n : String(n)
    }

    function formatIso(d) {
        return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate())
    }

    function todayIso() {
        return formatIso(new Date())
    }

    function yesterdayIso() {
        var d = new Date()
        d.setDate(d.getDate() - 1)
        return formatIso(d)
    }

    function parseIsoDate(str) {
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

    function computeRangeInfo(sStr, eStr, active) {
        if (!active) return { valid: false, invalid: false, label: "" }
        var s = parseIsoDate(sStr)
        var e = parseIsoDate(eStr)
        if (!s || !e) return { valid: false, invalid: false, label: "" }
        var diffMs = Date.UTC(e.getFullYear(), e.getMonth(), e.getDate()) - Date.UTC(s.getFullYear(), s.getMonth(), s.getDate())
        var diffDays = Math.round(diffMs / 86400000)
        if (diffDays < 0)
            return { valid: false, invalid: true, label: "Bitiş tarihi başlangıçtan önce olamaz" }
        var totalDays = diffDays + 1
        return { valid: true, invalid: false, label: "Süre: " + totalDays + " gün" }
    }

    function closeAllCalendars() {
        dateFieldSingle.closeCalendar()
        dateField.closeCalendar()
        endDateField.closeCalendar()
    }

    function setRangeMode(enabled) {
        closeAllCalendars()
        isRangeMode = enabled
        if (enabled && endDateField.text.trim() === "") {
            endDateField.text = todayIso()
        }
        errorText.text = ""
    }

    function setStartDate(iso) {
        dateField.text = iso
        dateFieldSingle.text = iso
    }

    function openAdd(defaultCategory, defaultTitle, defaultRating) {
        isEdit = false
        editId = 0
        currentTypeName = defaultCategory || (selectableTypes.length > 0 ? selectableTypes[0] : "Film")
        nameField.text = defaultTitle || ""
        setStartDate(todayIso())
        isRangeMode = false
        endDateField.text = ""
        ratingBar.rating = defaultRating || 0.0
        commentField.text = ""
        errorText.text = ""
        suggestionPopup.visible = false

        isOpen = true
        opacity = 1.0
        nameField.inputItem.forceActiveFocus()
    }

    function openEdit(actId) {
        var data = activityBridge.getActivityById(actId)
        if (!data || !data.id) return

        isEdit = true
        editId = actId
        currentTypeName = data.type || "Film"
        nameField.text = data.name || ""
        setStartDate(data.date || "")
        isRangeMode = Boolean(data.hasEndDate)
        endDateField.text = data.endDate || ""
        ratingBar.rating = data.rating || 0.0
        commentField.text = data.comment || ""
        errorText.text = ""
        suggestionPopup.visible = false

        isOpen = true
        opacity = 1.0
        nameField.inputItem.forceActiveFocus()
    }

    function close() {
        closeAllCalendars()
        isOpen = false
        opacity = 0.0
        suggestionPopup.visible = false
    }

    function save() {
        var tName = currentTypeName
        var nName = nameField.text.trim()
        var dVal = dateField.text.trim()
        var eVal = isRangeMode ? endDateField.text.trim() : ""
        var cVal = commentField.text.trim()
        var rVal = ratingBar.rating

        if (!nName) {
            errorText.text = "Lütfen faaliyet adını giriniz."
            return
        }

        if (!dVal || !parseIsoDate(dVal)) {
            errorText.text = "Lütfen geçerli bir başlangıç tarihi seçiniz (YYYY-MM-DD)."
            return
        }

        if (isRangeMode) {
            if (!eVal || !parseIsoDate(eVal)) {
                errorText.text = "Lütfen geçerli bir bitiş tarihi seçiniz (YYYY-MM-DD)."
                return
            }
            if (computeRangeInfo(dVal, eVal, true).invalid) {
                errorText.text = "Bitiş tarihi başlangıç tarihinden önce olamaz."
                return
            }
        }

        var success = false
        if (isEdit) {
            success = activityBridge.updateActivity(editId, tName, nName, dVal, cVal, rVal, eVal)
        } else {
            success = activityBridge.addActivity(tName, nName, dVal, cVal, rVal, eVal)
        }

        if (success) {
            root.close()
        }
    }

    // Modal Kart Gövdesi
    Rectangle {
        id: modalCard
        width: Math.min(parent.width - 40, 560)
        implicitHeight: formCol.implicitHeight + 48
        anchors.centerIn: parent
        radius: Theme.radiusLg
        color: Theme.bgCard
        border.color: Theme.borderLight
        border.width: 1
        scale: root.isOpen ? Math.max(0.95, root.opacity) : 0.96

        Behavior on scale { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic } }

        Column {
            id: formCol
            anchors.fill: parent
            anchors.margins: 24
            spacing: 16

            // Başlık & Kapat
            Item {
                width: parent.width
                height: 40

                Column {
                    anchors.left: parent.left
                    anchors.right: closeBtn.left
                    anchors.rightMargin: 12
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 3

                    Text {
                        text: root.isEdit ? "Faaliyeti Düzenle" : "Yeni Faaliyet Ekle"
                        font.pixelSize: Theme.fontLg
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.textPrimary
                    }

                    Text {
                        text: root.isEdit ? "Kayıt detaylarını güncelleyin" : "Listeye eklemek istediğiniz aktivite bilgilerini doldurun"
                        font.pixelSize: Theme.fontXs
                        font.family: Theme.fontFamily
                        color: Theme.textSecondary
                    }
                }

                Rectangle {
                    id: closeBtn
                    width: 32
                    height: 32
                    radius: 16
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    color: closeHover.containsMouse ? Theme.bgCardElevated : "transparent"

                    Icon {
                        name: Icons.close
                        size: 13
                        color: closeHover.containsMouse ? Theme.textPrimary : Theme.textSecondary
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

            Rectangle { width: parent.width; height: 1; color: Theme.borderSubtle }

            // Hata Mesajı
            Rectangle {
                visible: errorText.text !== ""
                width: parent.width
                height: errorText.implicitHeight + 14
                radius: Theme.radiusSm
                color: Qt.rgba(Theme.danger.r, Theme.danger.g, Theme.danger.b, 0.12)
                border.color: Qt.rgba(Theme.danger.r, Theme.danger.g, Theme.danger.b, 0.35)
                border.width: 1

                Text {
                    id: errorText
                    text: ""
                    anchors.left: parent.left
                    anchors.leftMargin: 12
                    anchors.right: parent.right
                    anchors.rightMargin: 12
                    anchors.verticalCenter: parent.verticalCenter
                    font.pixelSize: Theme.fontXs
                    font.weight: Font.Medium
                    font.family: Theme.fontFamily
                    color: Theme.dangerText
                    wrapMode: Text.WordWrap
                }
            }

            // 1. Tür / Kategori (Tek tık ikonlu pill'ler)
            Column {
                width: parent.width
                spacing: 7

                Text {
                    text: "Tür / Kategori"
                    font.pixelSize: Theme.fontXs
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                }

                Flow {
                    width: parent.width
                    spacing: 7

                    Repeater {
                        model: root.selectableTypes

                        Rectangle {
                            readonly property bool active: root.currentTypeName === modelData
                            height: 32
                            implicitWidth: tPillRow.implicitWidth + 20
                            radius: Theme.radiusMd
                            color: active
                                ? Theme.primaryGlow
                                : (tPillMouse.containsMouse ? Theme.bgCardElevated : Theme.bgInput)
                            border.color: active ? Theme.primary : Theme.borderSubtle
                            border.width: 1

                            Behavior on color { ColorAnimation { duration: Theme.animFast } }

                            Row {
                                id: tPillRow
                                anchors.centerIn: parent
                                spacing: 6

                                Icon {
                                    name: Theme.categoryIcon(modelData)
                                    size: 12
                                    color: parent.parent.active ? Theme.primaryLight : Theme.categoryColor(modelData)
                                    anchors.verticalCenter: parent.verticalCenter
                                }

                                Text {
                                    text: modelData
                                    font.pixelSize: Theme.fontXs
                                    font.weight: parent.parent.active ? Font.DemiBold : Font.Normal
                                    font.family: Theme.fontFamily
                                    color: parent.parent.active ? Theme.primaryLight : Theme.textPrimary
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                            }

                            MouseArea {
                                id: tPillMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.currentTypeName = modelData
                            }
                        }
                    }
                }
            }

            // 2. Faaliyet Adı (Dinamik ikonlu + Otomatik Tamamlama)
            Column {
                width: parent.width
                spacing: 6
                z: 10

                Text {
                    text: "Faaliyet Adı"
                    font.pixelSize: Theme.fontXs
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                }

                CustomTextField {
                    id: nameField
                    width: parent.width
                    placeholderText: "Örn: Inception, Breaking Bad, Suç ve Ceza..."
                    icon: Theme.categoryIcon(root.currentTypeName)

                    onTextEdited: function(txt) {
                        if (txt.length >= 2) {
                            suggestionDebounceTimer.restart()
                        } else {
                            suggestionDebounceTimer.stop()
                            suggestionPopup.visible = false
                        }
                    }

                    onAccepted: root.save()
                }

                Timer {
                    id: suggestionDebounceTimer
                    interval: 150
                    repeat: false
                    onTriggered: {
                        var txt = nameField.text
                        if (txt.length < 2) {
                            suggestionPopup.visible = false
                            return
                        }
                        var suggestions = activityBridge.getNameSuggestions(txt)
                        if (suggestions && suggestions.length > 0) {
                            suggestionList.model = suggestions
                            suggestionPopup.visible = true
                        } else {
                            suggestionPopup.visible = false
                        }
                    }
                }

                Rectangle {
                    id: suggestionPopup
                    visible: false
                    width: parent.width
                    height: Math.min(suggestionList.contentHeight + 8, 140)
                    color: Theme.bgCardElevated
                    border.color: Theme.borderLight
                    border.width: 1
                    radius: Theme.radiusMd
                    z: 99

                    ListView {
                        id: suggestionList
                        anchors.fill: parent
                        anchors.margins: 4
                        clip: true

                        delegate: Rectangle {
                            width: suggestionList.width
                            height: 30
                            radius: Theme.radiusSm
                            color: sugMouse.containsMouse ? Theme.primaryGlow : "transparent"

                            Text {
                                text: modelData
                                font.pixelSize: Theme.fontSm
                                font.family: Theme.fontFamily
                                color: Theme.textPrimary
                                anchors.left: parent.left
                                anchors.leftMargin: 8
                                anchors.verticalCenter: parent.verticalCenter
                            }

                            MouseArea {
                                id: sugMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    nameField.text = modelData
                                    suggestionPopup.visible = false
                                }
                            }
                        }
                    }
                }
            }

            // 3. Akıllı Tarih Bloğu (Tek Gün | Tarih Aralığı + Mini Takvim + Bugün/Dün + Süre)
            Column {
                width: parent.width
                spacing: 8
                z: 5

                Item {
                    width: parent.width
                    height: 28

                    Text {
                        anchors.left: parent.left
                        anchors.verticalCenter: parent.verticalCenter
                        text: "Tarih"
                        font.pixelSize: Theme.fontXs
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.textSecondary
                    }

                    // 2'li Segmented: Tek Gün | Tarih Aralığı
                    Rectangle {
                        anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter
                        height: 28
                        implicitWidth: rangeSegRow.implicitWidth + 4
                        radius: Theme.radiusSm + 2
                        color: Theme.bgInput
                        border.color: Theme.borderSubtle
                        border.width: 1

                        Row {
                            id: rangeSegRow
                            anchors.centerIn: parent
                            spacing: 2

                            Repeater {
                                model: [
                                    { "range": false, "label": "Tek Gün" },
                                    { "range": true,  "label": "Tarih Aralığı" }
                                ]

                                Rectangle {
                                    readonly property bool active: root.isRangeMode === modelData.range
                                    height: 22
                                    implicitWidth: rSegTxt.implicitWidth + 16
                                    radius: Theme.radiusSm
                                    color: active ? Theme.bgCardElevated : "transparent"
                                    border.color: active ? Theme.borderLight : "transparent"
                                    border.width: active ? 1 : 0

                                    Text {
                                        id: rSegTxt
                                        anchors.centerIn: parent
                                        text: modelData.label
                                        font.pixelSize: Theme.fontXs - 1
                                        font.weight: parent.active ? Font.DemiBold : Font.Normal
                                        font.family: Theme.fontFamily
                                        color: parent.active ? Theme.textPrimary : Theme.textSecondary
                                    }

                                    MouseArea {
                                        anchors.fill: parent
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: root.setRangeMode(modelData.range)
                                    }
                                }
                            }
                        }
                    }
                }

                // Tek Gün Görünümü: [DatePickerField] [Bugün] [Dün]
                Row {
                    id: singleDateRow
                    visible: !root.isRangeMode
                    width: parent.width
                    spacing: 8

                    DatePickerField {
                        id: dateFieldSingle
                        width: parent.width - quickBtns.width - 8
                        placeholderText: "YYYY-MM-DD"
                        onDateSelected: function(iso) { dateField.text = iso }
                    }

                    Row {
                        id: quickBtns
                        spacing: 6
                        anchors.verticalCenter: parent.verticalCenter

                        Rectangle {
                            readonly property bool active: dateField.text.trim() === root.todayIso()
                            height: 38
                            implicitWidth: tBtnTxt.implicitWidth + 24
                            radius: Theme.radiusMd
                            color: active ? Theme.primaryGlow : (tBtnMouse.containsMouse ? Theme.bgCardElevated : Theme.bgInput)
                            border.color: active ? Theme.primary : Theme.borderSubtle
                            border.width: 1

                            Text {
                                id: tBtnTxt
                                anchors.centerIn: parent
                                text: "Bugün"
                                font.pixelSize: Theme.fontXs
                                font.weight: parent.active ? Font.DemiBold : Font.Normal
                                font.family: Theme.fontFamily
                                color: parent.active ? Theme.primaryLight : Theme.textSecondary
                            }

                            MouseArea {
                                id: tBtnMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.setStartDate(root.todayIso())
                            }
                        }

                        Rectangle {
                            readonly property bool active: dateField.text.trim() === root.yesterdayIso()
                            height: 38
                            implicitWidth: yBtnTxt.implicitWidth + 24
                            radius: Theme.radiusMd
                            color: active ? Theme.primaryGlow : (yBtnMouse.containsMouse ? Theme.bgCardElevated : Theme.bgInput)
                            border.color: active ? Theme.primary : Theme.borderSubtle
                            border.width: 1

                            Text {
                                id: yBtnTxt
                                anchors.centerIn: parent
                                text: "Dün"
                                font.pixelSize: Theme.fontXs
                                font.weight: parent.active ? Font.DemiBold : Font.Normal
                                font.family: Theme.fontFamily
                                color: parent.active ? Theme.primaryLight : Theme.textSecondary
                            }

                            MouseArea {
                                id: yBtnMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.setStartDate(root.yesterdayIso())
                            }
                        }
                    }
                }

                // Tarih Aralığı Görünümü: [Başlangıç] → [Bitiş]
                Row {
                    id: rangeDateRow
                    visible: root.isRangeMode
                    width: parent.width
                    spacing: 10

                    Column {
                        width: (parent.width - 36) / 2
                        spacing: 5

                        Text {
                            text: "Başlangıç"
                            font.pixelSize: Theme.fontXs - 1
                            font.family: Theme.fontFamily
                            color: Theme.textMuted
                        }

                        DatePickerField {
                            id: dateField
                            width: parent.width
                            placeholderText: "YYYY-MM-DD"
                            hasError: root.isInvalidRange
                            onDateSelected: function(iso) { dateFieldSingle.text = iso }
                        }
                    }

                    Item {
                        width: 16
                        height: 60

                        Icon {
                            name: Icons.arrow_right
                            size: 12
                            color: root.isInvalidRange ? Theme.dangerText : Theme.textMuted
                            anchors.horizontalCenter: parent.horizontalCenter
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: 13
                        }
                    }

                    Column {
                        width: (parent.width - 36) / 2
                        spacing: 5

                        Text {
                            text: "Bitiş"
                            font.pixelSize: Theme.fontXs - 1
                            font.family: Theme.fontFamily
                            color: Theme.textMuted
                        }

                        DatePickerField {
                            id: endDateField
                            width: parent.width
                            placeholderText: "YYYY-MM-DD"
                            hasError: root.isInvalidRange
                        }
                    }
                }

                // Otomatik Süre Rozeti / Uyarı Satırı
                Rectangle {
                    visible: root.isRangeMode && (root.rangeInfo.valid || root.rangeInfo.invalid)
                    height: 24
                    implicitWidth: durRow.implicitWidth + 16
                    radius: Theme.radiusSm
                    color: root.rangeInfo.invalid
                        ? Qt.rgba(Theme.danger.r, Theme.danger.g, Theme.danger.b, 0.14)
                        : Theme.primaryGlow
                    border.color: root.rangeInfo.invalid
                        ? Qt.rgba(Theme.danger.r, Theme.danger.g, Theme.danger.b, 0.4)
                        : Qt.rgba(Theme.primary.r, Theme.primary.g, Theme.primary.b, 0.35)
                    border.width: 1

                    Row {
                        id: durRow
                        anchors.centerIn: parent
                        spacing: 6

                        Icon {
                            name: root.rangeInfo.invalid ? Icons.warning : Icons.clock
                            size: 10
                            color: root.rangeInfo.invalid ? Theme.dangerText : Theme.primaryLight
                            anchors.verticalCenter: parent.verticalCenter
                        }

                        Text {
                            text: root.rangeInfo.label
                            font.pixelSize: Theme.fontXs - 1
                            font.weight: Font.Medium
                            font.family: Theme.fontFamily
                            color: root.rangeInfo.invalid ? Theme.dangerText : Theme.primaryLight
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }
                }
            }

            // 4. Puanlama (1-10 Yıldız)
            Column {
                width: parent.width
                spacing: 6

                Text {
                    text: "Değerlendirme Puanı (1 - 10)"
                    font.pixelSize: Theme.fontXs
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                }

                RatingStars {
                    id: ratingBar
                    starSize: 22
                }
            }

            // 5. Yorum & Notlar
            Column {
                width: parent.width
                spacing: 6

                Text {
                    text: "Yorum & Kişisel Notlar (İsteğe Bağlı)"
                    font.pixelSize: Theme.fontXs
                    font.weight: Font.DemiBold
                    font.family: Theme.fontFamily
                    color: Theme.textSecondary
                }

                Rectangle {
                    width: parent.width
                    height: 74
                    radius: Theme.radiusMd
                    color: Theme.bgInput
                    border.color: commentField.activeFocus ? Theme.borderFocus : Theme.borderSubtle
                    border.width: 1

                    ScrollView {
                        anchors.fill: parent
                        anchors.margins: 8

                        TextArea {
                            id: commentField
                            placeholderText: "Bu aktivite hakkında düşünceleriniz, bölüm notları..."
                            placeholderTextColor: Theme.textMuted
                            color: Theme.textPrimary
                            font.pixelSize: Theme.fontSm
                            font.family: Theme.fontFamily
                            wrapMode: TextArea.Wrap
                            background: Item {}
                        }
                    }
                }
            }

            // Alt Aksiyon Butonları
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
                    text: root.isEdit ? "Değişiklikleri Kaydet" : "Faaliyeti Ekle"
                    icon: root.isEdit ? Icons.save : Icons.add
                    variant: "primary"
                    onClicked: root.save()
                }
            }
        }
    }

    // Modal dışına tıklayınca kapat
    MouseArea {
        anchors.fill: parent
        z: -1
        onClicked: root.close()
    }
}
