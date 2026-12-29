// qml/views/PlansView.qml
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"
import "../components"
import "../modals"

Rectangle {
    id: root

    color: Theme.bgApp

    property int pendingDeletePlanId: 0
    signal convertToActivity(int planId, string category, string title)

    ScrollView {
        id: mainScroll
        anchors.fill: parent
        contentWidth: availableWidth
        clip: true

        Column {
            width: parent.width - 56
            anchors.horizontalCenter: parent.horizontalCenter
            topPadding: 28
            bottomPadding: 36
            spacing: 18

            // --- 1. Üst Başlık & Butonlar ---
            Item {
                width: parent.width
                height: 44

                Column {
                    anchors.left: parent.left
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 4

                    Text {
                        text: "Sırada & Hedefler"
                        font.pixelSize: Theme.fontTitle
                        font.weight: Font.DemiBold
                        font.family: Theme.fontFamily
                        color: Theme.textPrimary
                    }

                    Text {
                        text: "İzleme, okuma ve deneyim listeniz ile faaliyetlerden canlı beslenen yıllık hedefleriniz"
                        font.pixelSize: Theme.fontSm
                        font.family: Theme.fontFamily
                        color: Theme.textSecondary
                    }
                }

                Row {
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 8

                    CustomButton {
                        text: "Klasörler"
                        icon: Icons.folder
                        variant: "secondary"
                        onClicked: folderManageModal.open()
                    }

                    CustomButton {
                        text: "Yıllık Hedef"
                        icon: Icons.nav_plans
                        variant: "secondary"
                        onClicked: yearlyGoalModal.openAdd(planBridge.goalsYear)
                    }

                    CustomButton {
                        text: "Yeni Öğe"
                        icon: Icons.add
                        variant: "primary"
                        onClicked: planFormModal.openAdd(planBridge.activeFolderId)
                    }
                }
            }

            // --- 2. Canlı Yıllık Hedefler Şeridi ---
            Rectangle {
                width: parent.width
                implicitHeight: goalsCol.implicitHeight + 28
                radius: Theme.radiusLg
                color: Theme.bgCard
                border.color: Theme.borderSubtle
                border.width: 1

                Column {
                    id: goalsCol
                    anchors.fill: parent
                    anchors.margins: 14
                    anchors.leftMargin: 18
                    anchors.rightMargin: 18
                    spacing: 12

                    RowLayout {
                        width: parent.width
                        spacing: 10

                        Row {
                            spacing: 6
                            Layout.alignment: Qt.AlignVCenter

                            Rectangle {
                                width: 24
                                height: 24
                                radius: Theme.radiusSm
                                color: Theme.bgInput
                                border.color: prevYearHover.containsMouse ? Theme.borderLight : Theme.borderSubtle
                                border.width: 1
                                Icon {
                                    name: Icons.chevron_left
                                    size: 9
                                    color: prevYearHover.containsMouse ? Theme.textPrimary : Theme.textMuted
                                    anchors.centerIn: parent
                                }
                                MouseArea {
                                    id: prevYearHover
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: planBridge.setGoalsYear(planBridge.goalsYear - 1)
                                }
                            }

                            Text {
                                text: planBridge.goalsYear + " Yıllık Hedefleri"
                                font.pixelSize: Theme.fontMd
                                font.weight: Font.DemiBold
                                font.family: Theme.fontFamily
                                color: Theme.textPrimary
                                anchors.verticalCenter: parent.verticalCenter
                                leftPadding: 4
                                rightPadding: 4
                            }

                            Rectangle {
                                width: 24
                                height: 24
                                radius: Theme.radiusSm
                                color: nextYearHover.containsMouse ? Theme.bgInput : "transparent"
                                border.color: nextYearHover.containsMouse ? Theme.borderLight : Theme.borderSubtle
                                border.width: 1
                                Icon {
                                    name: Icons.chevron_right
                                    size: 9
                                    color: nextYearHover.containsMouse ? Theme.textPrimary : Theme.textMuted
                                    anchors.centerIn: parent
                                }
                                MouseArea {
                                    id: nextYearHover
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: planBridge.setGoalsYear(planBridge.goalsYear + 1)
                                }
                            }
                        }

                        Text {
                            text: "Faaliyet kayıtlarınızdan otomatik güncellenir"
                            font.pixelSize: Theme.fontXs
                            font.family: Theme.fontFamily
                            color: Theme.textMuted
                            Layout.alignment: Qt.AlignVCenter
                        }

                        Item { Layout.fillWidth: true }

                        CustomButton {
                            text: "Hedef Ekle"
                            icon: Icons.add
                            variant: "ghost"
                            fontSize: Theme.fontXs + 1
                            implicitHeight: 30
                            onClicked: yearlyGoalModal.openAdd(planBridge.goalsYear)
                        }
                    }

                    // Hedef yokken sade çağrı satırı
                    Rectangle {
                        width: parent.width
                        height: 44
                        radius: Theme.radiusMd
                        color: Theme.bgInput
                        border.color: Theme.borderSubtle
                        border.width: 1
                        visible: planBridge.yearlyGoals.length === 0

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 14
                            anchors.rightMargin: 14

                            Text {
                                text: planBridge.goalsYear + " yılı için henüz sayısal hedef belirlenmedi (ör. \"24 Kitap\", \"30 Film\")."
                                font.pixelSize: Theme.fontXs + 1
                                font.family: Theme.fontFamily
                                color: Theme.textMuted
                            }

                            Item { Layout.fillWidth: true }

                            CustomButton {
                                text: "İlk Hedefi Belirle"
                                variant: "secondary"
                                fontSize: Theme.fontXs
                                implicitHeight: 28
                                onClicked: yearlyGoalModal.openAdd(planBridge.goalsYear)
                            }
                        }
                    }

                    // Hedef Kartları (Dengeli GridLayout)
                    GridLayout {
                        width: parent.width
                        visible: planBridge.yearlyGoals.length > 0
                        columns: Math.max(1, Math.min(planBridge.yearlyGoals.length, Math.floor((parent.width + 12) / 230)))
                        columnSpacing: 12
                        rowSpacing: 12

                        Repeater {
                            model: planBridge.yearlyGoals

                            Rectangle {
                                id: goalCard
                                Layout.fillWidth: true
                                Layout.preferredHeight: 80
                                radius: Theme.radiusMd
                                color: goalCardHover.containsMouse ? Theme.bgCardElevated : Theme.bgInput
                                border.color: goalCardHover.containsMouse ? Theme.borderLight : Theme.borderSubtle
                                border.width: 1

                                Behavior on color { ColorAnimation { duration: Theme.animFast } }
                                Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

                                ColumnLayout {
                                    anchors.fill: parent
                                    anchors.margins: 12
                                    spacing: 8

                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 7

                                        Rectangle {
                                            width: 7
                                            height: 7
                                            radius: 3.5
                                            color: modelData.reached ? Theme.success : modelData.color
                                        }

                                        Text {
                                            text: modelData.category
                                            font.pixelSize: Theme.fontSm
                                            font.weight: Font.DemiBold
                                            font.family: Theme.fontFamily
                                            color: Theme.textPrimary
                                            elide: Text.ElideRight
                                        }

                                        Item { Layout.fillWidth: true }

                                        Rectangle {
                                            width: 18
                                            height: 18
                                            radius: 9
                                            visible: goalCardHover.containsMouse || delGoalHover.containsMouse
                                            color: delGoalHover.containsMouse ? Qt.rgba(Theme.danger.r, Theme.danger.g, Theme.danger.b, 0.2) : "transparent"

                                            Icon {
                                                name: Icons.close
                                                size: 9
                                                color: delGoalHover.containsMouse ? Theme.dangerText : Theme.textMuted
                                                anchors.centerIn: parent
                                            }

                                            MouseArea {
                                                id: delGoalHover
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: planBridge.deleteYearlyGoal(modelData.id)
                                            }
                                        }
                                    }

                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 8

                                        Text {
                                            text: modelData.current + " / " + modelData.target
                                            font.pixelSize: Theme.fontSm
                                            font.weight: Font.DemiBold
                                            font.family: Theme.fontFamily
                                            color: Theme.textPrimary
                                        }

                                        Item { Layout.fillWidth: true }

                                        Row {
                                            spacing: 4

                                            Icon {
                                                visible: modelData.reached
                                                name: Icons.check
                                                size: 10
                                                color: Theme.successText
                                                anchors.verticalCenter: parent.verticalCenter
                                            }

                                            Text {
                                                text: modelData.reached ? "Ulaşıldı" : ("%" + modelData.percent)
                                                font.pixelSize: Theme.fontXs
                                                font.weight: Font.DemiBold
                                                font.family: Theme.fontFamily
                                                color: modelData.reached ? Theme.successText : Theme.textSecondary
                                                anchors.verticalCenter: parent.verticalCenter
                                            }
                                        }
                                    }

                                    Rectangle {
                                        Layout.fillWidth: true
                                        height: 5
                                        radius: 2.5
                                        color: Theme.borderSubtle

                                        Rectangle {
                                            width: parent.width * Math.min(1, modelData.percent / 100)
                                            height: parent.height
                                            radius: 2.5
                                            color: modelData.reached ? Theme.success : modelData.color

                                            Behavior on width { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic } }
                                        }
                                    }
                                }

                                MouseArea {
                                    id: goalCardHover
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    z: -1
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: yearlyGoalModal.openEdit(modelData.category, modelData.year, modelData.target)
                                }
                            }
                        }
                    }
                }
            }

            // --- 3. Liste Başlığı, Klasör Sekmeleri & Filtre Çubuğu ---
            Item {
                width: parent.width
                height: 36

                ScrollView {
                    anchors.left: parent.left
                    anchors.right: filterMiniRow.left
                    anchors.rightMargin: 12
                    anchors.verticalCenter: parent.verticalCenter
                    height: 36
                    contentWidth: folderListRow.width
                    ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                    clip: true

                    Row {
                        id: folderListRow
                        spacing: 6

                        Repeater {
                            model: planBridge.folders

                            Rectangle {
                                height: 34
                                implicitWidth: folderTabRow.implicitWidth + 22
                                radius: Theme.radiusMd
                                property bool isActive: planBridge.activeFolderId === modelData.id
                                color: isActive ? Theme.bgCardElevated : (folderMouse.containsMouse ? Qt.rgba(Theme.bgCardElevated.r, Theme.bgCardElevated.g, Theme.bgCardElevated.b, 0.55) : Theme.bgCard)
                                border.color: isActive ? Theme.borderLight : Theme.borderSubtle
                                border.width: 1

                                Behavior on color { ColorAnimation { duration: Theme.animFast } }

                                Row {
                                    id: folderTabRow
                                    anchors.centerIn: parent
                                    spacing: 7

                                    Icon {
                                        name: modelData.id === 0 ? Icons.folder_open : Icons.folder
                                        size: 11
                                        color: parent.parent.isActive ? Theme.primaryLight : Theme.textMuted
                                        anchors.verticalCenter: parent.verticalCenter
                                    }

                                    Text {
                                        text: modelData.name
                                        font.pixelSize: Theme.fontSm
                                        font.weight: parent.parent.isActive ? Font.DemiBold : Font.Normal
                                        font.family: Theme.fontFamily
                                        color: parent.parent.isActive ? Theme.textPrimary : Theme.textSecondary
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }

                                MouseArea {
                                    id: folderMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: planBridge.setActiveFolder(modelData.id)
                                }
                            }
                        }
                    }
                }

                Row {
                    id: filterMiniRow
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 8

                    CustomComboBox {
                        width: 140
                        implicitHeight: 34
                        model: ["Tüm Kapsam", "Aylık", "Yıllık"]
                        onActivated: {
                            var val = "all"
                            if (currentIndex === 1) val = "monthly"
                            else if (currentIndex === 2) val = "yearly"
                            planBridge.setScopeFilter(val)
                        }
                    }

                    CustomComboBox {
                        width: 138
                        implicitHeight: 34
                        model: ["Tüm Durum", "Planlandı", "Devam Eden", "Tamamlanan"]
                        onActivated: {
                            var val = "all"
                            if (currentIndex === 1) val = "planned"
                            else if (currentIndex === 2) val = "in_progress"
                            else if (currentIndex === 3) val = "completed"
                            planBridge.setStatusFilter(val)
                        }
                    }
                }
            }

            // --- 4. Özet Rozet Satırı ---
            Row {
                spacing: 8

                Badge {
                    text: "Toplam: " + planBridge.totalPlansCount
                    badgeColor: Theme.textSecondary
                }

                Badge {
                    text: "Devam Eden: " + planBridge.inProgressPlansCount
                    badgeColor: Theme.primary
                    dotColor: Theme.primary
                }

                Badge {
                    text: "Tamamlanan: " + planBridge.completedPlansCount
                    badgeColor: Theme.success
                    dotColor: Theme.success
                }
            }

            // --- 5. Sırada / Watchlist Kartları ---
            Item {
                width: parent.width
                height: planBridge.totalPlansCount === 0 ? 240 : planGrid.contentHeight

                EmptyState {
                    anchors.centerIn: parent
                    visible: planBridge.totalPlansCount === 0
                    icon: Icons.nav_plans
                    title: "Listeniz Henüz Boş"
                    description: "Keşfet'ten beğendiklerinizi ekleyin veya sonra izlemek/okumak istediğiniz öğeleri buraya not edin."
                    actionText: "İlk Öğeyi Ekle"
                    onActionClicked: planFormModal.openAdd(planBridge.activeFolderId)
                }

                GridView {
                    id: planGrid
                    anchors.fill: parent
                    visible: planBridge.totalPlansCount > 0
                    interactive: false
                    readonly property int cardGap: 14
                    readonly property int minCellWidth: 315
                    cellWidth: Math.floor(width / Math.max(1, Math.floor(width / minCellWidth)))
                    cellHeight: 176 + cardGap
                    model: planBridge.model

                    delegate: Item {
                        width: planGrid.cellWidth
                        height: planGrid.cellHeight

                        Rectangle {
                            id: planCard
                            width: parent.width - planGrid.cardGap
                            height: parent.height - planGrid.cardGap
                            anchors.centerIn: parent
                            radius: Theme.radiusLg
                            color: planCardMouse.containsMouse ? Theme.bgCardElevated : Theme.bgCard
                            border.color: planCardMouse.containsMouse ? Theme.borderLight : Theme.borderSubtle
                            border.width: 1

                            Behavior on color { ColorAnimation { duration: Theme.animFast } }
                            Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 16
                                spacing: 10

                                // Üst Rozetler
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6

                                    Badge {
                                        text: periodText
                                        badgeColor: Theme.textSecondary
                                    }

                                    Badge {
                                        text: planFolderName
                                        badgeColor: Theme.primary
                                    }

                                    Item { Layout.fillWidth: true }

                                    Badge {
                                        text: planPriority === "high" ? "Yüksek" : (planPriority === "low" ? "Düşük" : "Orta")
                                        badgeColor: priorityColor
                                        dotColor: priorityColor
                                    }
                                }

                                // Başlık
                                Text {
                                    Layout.fillWidth: true
                                    text: planTitle
                                    font.pixelSize: Theme.fontMd + 1
                                    font.weight: Font.DemiBold
                                    font.family: Theme.fontFamily
                                    color: Theme.textPrimary
                                    elide: Text.ElideRight
                                }

                                // Açıklama
                                Text {
                                    Layout.fillWidth: true
                                    text: planDescription
                                    visible: planDescription !== ""
                                    font.pixelSize: Theme.fontXs + 1
                                    font.family: Theme.fontFamily
                                    color: Theme.textSecondary
                                    elide: Text.ElideRight
                                    maximumLineCount: 2
                                    wrapMode: Text.WordWrap
                                }

                                Item { Layout.fillHeight: true }

                                Rectangle {
                                    Layout.fillWidth: true
                                    height: 1
                                    color: Theme.borderSubtle
                                }

                                // Alt Aksiyon Çubuğu (Durum + Faaliyete Aktar + Düzenle/Sil)
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6

                                    // Hızlı Durum Değiştirme
                                    Rectangle {
                                        height: 26
                                        implicitWidth: statusBtnRow.implicitWidth + 14
                                        radius: Theme.radiusSm
                                        color: Qt.rgba(Qt.color(statusColor).r, Qt.color(statusColor).g, Qt.color(statusColor).b, 0.12)
                                        border.color: Qt.rgba(Qt.color(statusColor).r, Qt.color(statusColor).g, Qt.color(statusColor).b, 0.28)
                                        border.width: 1

                                        Row {
                                            id: statusBtnRow
                                            anchors.centerIn: parent
                                            spacing: 5

                                            Icon {
                                                name: planStatus === "completed" ? Icons.check : (planStatus === "in_progress" ? Icons.circle_play : Icons.clock)
                                                size: 10
                                                color: Theme.readableOn(statusColor)
                                                anchors.verticalCenter: parent.verticalCenter
                                            }

                                            Text {
                                                text: planStatus === "completed" ? "Tamamlandı" : (planStatus === "in_progress" ? "Devam" : "Sırada")
                                                font.pixelSize: Theme.fontXs
                                                font.weight: Font.DemiBold
                                                font.family: Theme.fontFamily
                                                color: Theme.readableOn(statusColor)
                                                anchors.verticalCenter: parent.verticalCenter
                                            }
                                        }

                                        MouseArea {
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: {
                                                var nextStatus = "in_progress"
                                                if (planStatus === "planned") nextStatus = "in_progress"
                                                else if (planStatus === "in_progress") nextStatus = "completed"
                                                else if (planStatus === "completed") nextStatus = "planned"
                                                planBridge.updateStatus(planId, nextStatus)
                                            }
                                        }
                                    }

                                    // Faaliyete Aktar Butonu (henüz tamamlanmadıysa)
                                    Rectangle {
                                        visible: planStatus !== "completed"
                                        height: 26
                                        implicitWidth: transferRow.implicitWidth + 14
                                        radius: Theme.radiusSm
                                        color: transferHover.containsMouse ? Theme.primaryGlow : Theme.bgInput
                                        border.color: transferHover.containsMouse ? Theme.primary : Theme.borderSubtle
                                        border.width: 1

                                        Row {
                                            id: transferRow
                                            anchors.centerIn: parent
                                            spacing: 5

                                            Icon {
                                                name: Icons.arrow_right
                                                size: 9
                                                color: transferHover.containsMouse ? Theme.primaryLight : Theme.textSecondary
                                                anchors.verticalCenter: parent.verticalCenter
                                            }

                                            Text {
                                                text: "Aktar"
                                                font.pixelSize: Theme.fontXs
                                                font.weight: Font.DemiBold
                                                font.family: Theme.fontFamily
                                                color: transferHover.containsMouse ? Theme.primaryLight : Theme.textSecondary
                                                anchors.verticalCenter: parent.verticalCenter
                                            }
                                        }

                                        MouseArea {
                                            id: transferHover
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            cursorShape: Qt.PointingHandCursor
                                            ToolTip.visible: containsMouse
                                            ToolTip.text: "Faaliyet Ekle formuna aktar ve kaydedince tamamlandı işaretle"
                                            ToolTip.delay: 350
                                            onClicked: {
                                                var parsed = planBridge.parsePlanForActivity(planId)
                                                root.convertToActivity(planId, parsed.category || "", parsed.title || planTitle)
                                            }
                                        }
                                    }

                                    Item { Layout.fillWidth: true }

                                    Rectangle {
                                        width: 26
                                        height: 26
                                        radius: Theme.radiusSm
                                        color: pEditHover.containsMouse ? Theme.bgInput : "transparent"

                                        Icon {
                                            name: Icons.edit
                                            size: 11
                                            color: pEditHover.containsMouse ? Theme.primaryLight : Theme.textMuted
                                            anchors.centerIn: parent
                                        }

                                        MouseArea {
                                            id: pEditHover
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: planFormModal.openEdit(planId)
                                        }
                                    }

                                    Rectangle {
                                        width: 26
                                        height: 26
                                        radius: Theme.radiusSm
                                        color: pDelHover.containsMouse ? Qt.rgba(Theme.danger.r, Theme.danger.g, Theme.danger.b, 0.16) : "transparent"

                                        Icon {
                                            name: Icons.delete_icon
                                            size: 11
                                            color: pDelHover.containsMouse ? Theme.dangerText : Theme.textMuted
                                            anchors.centerIn: parent
                                        }

                                        MouseArea {
                                            id: pDelHover
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: {
                                                root.pendingDeletePlanId = planId
                                                confirmDeletePlanModal.message = "'" + planTitle + "' öğesini listeden silmek istediğinize emin misiniz?"
                                                confirmDeletePlanModal.open()
                                            }
                                        }
                                    }
                                }
                            }

                            MouseArea {
                                id: planCardMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                z: -1
                                onDoubleClicked: planFormModal.openEdit(planId)
                            }
                        }
                    }
                }
            }
        }
    }

    // Modallar
    PlanFormModal {
        id: planFormModal
    }

    FolderManageModal {
        id: folderManageModal
    }

    YearlyGoalModal {
        id: yearlyGoalModal
    }

    ConfirmationModal {
        id: confirmDeletePlanModal
        title: "Öğeyi Sil"
        confirmText: "Sil"
        isDanger: true
        onConfirmed: {
            if (root.pendingDeletePlanId > 0) {
                planBridge.deletePlan(root.pendingDeletePlanId)
                root.pendingDeletePlanId = 0
            }
        }
    }
}
