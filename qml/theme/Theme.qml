// qml/theme/Theme.qml
pragma Singleton
import QtQuick

QtObject {
    id: theme

    // --- Tema Modu ---
    property bool isDark: true

    // Açılışta renk geçiş animasyonu oynamasın; Main.qml ilk frame sonrası açar.
    property bool animEnabled: false

    // --- Renk Paleti (Linear / Raycast Obsidian + Rafine Açık Tema) ---
    property color bgApp: isDark ? "#0B0B0F" : "#F6F7F9"
    Behavior on bgApp { enabled: theme.animEnabled; ColorAnimation { duration: theme.animNormal; easing.type: Easing.InOutQuad } }
    property color bgSidebar: isDark ? "#0F1015" : "#FFFFFF"
    Behavior on bgSidebar { enabled: theme.animEnabled; ColorAnimation { duration: theme.animNormal; easing.type: Easing.InOutQuad } }
    property color bgCard: isDark ? "#14151B" : "#FFFFFF"
    Behavior on bgCard { enabled: theme.animEnabled; ColorAnimation { duration: theme.animNormal; easing.type: Easing.InOutQuad } }
    property color bgCardElevated: isDark ? "#1C1E26" : "#EFF1F5"
    Behavior on bgCardElevated { enabled: theme.animEnabled; ColorAnimation { duration: theme.animNormal; easing.type: Easing.InOutQuad } }
    property color bgInput: isDark ? "#0E0F14" : "#F1F3F7"
    Behavior on bgInput { enabled: theme.animEnabled; ColorAnimation { duration: theme.animNormal; easing.type: Easing.InOutQuad } }
    readonly property color bgModalOverlay: "#CC050508" // %80 karartmalı obsidian modal zemin

    // --- Vurgu Renkleri (Kısıtlı, rafine Linear tonları) ---
    readonly property color primary: "#5E6AD2"        // Linear İndigo
    readonly property color primaryHover: "#4F5BC4"   // Koyu İndigo Pressed
    property color primaryLight: isDark ? "#818CF8" : "#4338CA"
    Behavior on primaryLight { enabled: theme.animEnabled; ColorAnimation { duration: theme.animNormal; easing.type: Easing.InOutQuad } }
    property color primaryGlow: isDark ? "#245E6AD2" : "#185E6AD2"
    readonly property color accent: "#8B7CF6"         // Yumuşak Mor Vurgu
    readonly property color success: "#22A06B"        // Sakin Zümrüt
    readonly property color warning: "#D99B26"        // Sıcak Amber
    readonly property color danger: "#D94B57"         // Sakin Kırmızı
    readonly property color info: "#3898C4"           // Sakin Mavi-Cyan

    // --- Metin Renkleri ---
    property color textPrimary: isDark ? "#F4F5F7" : "#111318"
    Behavior on textPrimary { enabled: theme.animEnabled; ColorAnimation { duration: theme.animNormal; easing.type: Easing.InOutQuad } }
    property color textSecondary: isDark ? "#9CA3AF" : "#4B5563"
    Behavior on textSecondary { enabled: theme.animEnabled; ColorAnimation { duration: theme.animNormal; easing.type: Easing.InOutQuad } }
    property color textMuted: isDark ? "#7C8294" : "#667085"
    Behavior on textMuted { enabled: theme.animEnabled; ColorAnimation { duration: theme.animNormal; easing.type: Easing.InOutQuad } }

    // --- Okunabilir vurgu metin renkleri (açık zeminde koyu, koyu zeminde parlak ton) ---
    readonly property color warningText: isDark ? "#EAB354" : "#92570D"
    readonly property color successText: isDark ? "#4ADE9B" : "#157A4F"
    readonly property color dangerText: isDark ? "#F27480" : "#B4232E"
    readonly property color accentText: isDark ? "#A99DF9" : "#5B48D6"
    readonly property color infoText: isDark ? "#67BFE3" : "#12688C"

    // Renkli (yarı saydam) zemin üstündeki yazı için temaya uygun ton: koyu temada parlak, açık temada koyu
    function readableOn(c) {
        return isDark ? Qt.lighter(c, 1.28) : Qt.darker(c, 1.65)
    }

    // Dolu (opak) renkli zemin üstü yazı: açık zeminde koyu, koyu zeminde beyaz (WCAG luminance)
    function textOnFilled(c) {
        function ch(v) { return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4) }
        var lum = 0.2126 * ch(c.r) + 0.7152 * ch(c.g) + 0.0722 * ch(c.b)
        return lum > 0.38 ? "#111318" : "#FFFFFF"
    }

    // --- Kenarlıklar (Hairline) ---
    property color borderSubtle: isDark ? "#232530" : "#E4E7EC"
    Behavior on borderSubtle { enabled: theme.animEnabled; ColorAnimation { duration: theme.animNormal; easing.type: Easing.InOutQuad } }
    readonly property color borderFocus: "#5E6AD2"    // Odaklanmış kenarlık
    property color borderLight: isDark ? "#313444" : "#D0D5DD"
    Behavior on borderLight { enabled: theme.animEnabled; ColorAnimation { duration: theme.animNormal; easing.type: Easing.InOutQuad } }

    // --- Kategori Renkleri (Rafine / Dengeli Doygunluk) ---
    function categoryColor(type) {
        if (!type) return "#71788C"
        var t = type.toLowerCase()
        if (t.indexOf("film") !== -1) return "#6378E8"
        if (t.indexOf("dizi") !== -1) return "#9B7BEA"
        if (t.indexOf("oyun") !== -1) return "#34B383"
        if (t.indexOf("kitap") !== -1) return "#D69E4E"
        if (t.indexOf("kurs") !== -1 || t.indexOf("eğitim") !== -1) return "#D46B96"
        if (t.indexOf("şehir") !== -1 || t.indexOf("gezi") !== -1) return "#45A8C7"
        return "#71788C"
    }

    // --- Kategori İkonu ---
    function categoryIcon(type) {
        if (!type) return Icons.folder
        var t = type.toLowerCase()
        if (t.indexOf("film") !== -1) return Icons.film
        if (t.indexOf("dizi") !== -1) return Icons.tv
        if (t.indexOf("oyun") !== -1) return Icons.game
        if (t.indexOf("kitap") !== -1) return Icons.book
        if (t.indexOf("kurs") !== -1 || t.indexOf("eğitim") !== -1) return Icons.course
        if (t.indexOf("şehir") !== -1 || t.indexOf("gezi") !== -1) return Icons.city
        return Icons.folder
    }

    // --- Kategori Fallback Kapak Görseli (2:3) ---
    function categoryCover(type) {
        if (!type) return ""
        var t = type.toLowerCase()
        if (t.indexOf("film") !== -1) return Qt.resolvedUrl("../../assets/covers/film.jpg")
        if (t.indexOf("dizi") !== -1) return Qt.resolvedUrl("../../assets/covers/dizi.jpg")
        if (t.indexOf("oyun") !== -1) return Qt.resolvedUrl("../../assets/covers/oyun.jpg")
        if (t.indexOf("kitap") !== -1) return Qt.resolvedUrl("../../assets/covers/kitap.jpg")
        if (t.indexOf("kurs") !== -1 || t.indexOf("eğitim") !== -1) return Qt.resolvedUrl("../../assets/covers/kurs.jpg")
        if (t.indexOf("şehir") !== -1 || t.indexOf("gezi") !== -1) return Qt.resolvedUrl("../../assets/covers/sehir.jpg")
        return ""
    }

    // --- Yuvarlaklık (Border Radius — Daha keskin / hassas) ---
    readonly property int radiusSm: 6
    readonly property int radiusMd: 8
    readonly property int radiusLg: 12
    readonly property int radiusXl: 16

    // --- Tipografi & İkon Fontu (Qt tek font ailesi adı bekler) ---
    readonly property string fontFamily: "Segoe UI"
    readonly property FontLoader iconFontLoader: FontLoader {
        source: "../../assets/fonts/fa-solid-900.ttf"
    }
    readonly property string iconFontFamily: iconFontLoader.name !== "" ? iconFontLoader.name : "Font Awesome 6 Free"

    readonly property int fontXs: 11
    readonly property int fontSm: 13
    readonly property int fontMd: 14
    readonly property int fontLg: 17
    readonly property int fontXl: 20
    readonly property int fontTitle: 24

    // --- Animasyon Süreleri ---
    readonly property int animFast: 140
    readonly property int animNormal: 220
    readonly property int animSlow: 360
}
