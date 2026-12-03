import QtQuick

QtObject {
    id: theme

    // Monochrome Elegance (Strictly black, white, gray)
    readonly property color background: "#000000"
    readonly property color surface: "#0a0a0a"
    readonly property color panel: "#141414"
    readonly property color hover: "#1f1f1f"
    readonly property color border: "#262626"
    readonly property color textPrimary: "#ffffff"
    readonly property color textSecondary: "#a3a3a3"
    readonly property color textMuted: "#525252"
    
    // Status indicators (non-color dependent as much as possible)
    readonly property color statusWorking: "#ffffff"
    readonly property color statusDone: "#ffffff"
    readonly property color statusIdle: "#525252"
    readonly property color statusBlocked: "#a3a3a3"

    // Typography
    readonly property string sansFont: "Inter"
    readonly property string monoFont: "JetBrains Mono"
    readonly property int fontSizeXs: 11
    readonly property int fontSizeSm: 12
    readonly property int fontSizeBase: 13
    readonly property int fontSizeLg: 14
    readonly property int fontSizeXl: 18
    readonly property int fontSize2xl: 24
    readonly property int fontSize3xl: 32

    // Spacing (8px grid)
    readonly property int space1: 4
    readonly property int space2: 8
    readonly property int space3: 12
    readonly property int space4: 16
    readonly property int space6: 24
    readonly property int space8: 32

    // Radius
    readonly property int radiusSm: 4
    readonly property int radiusMd: 6
    readonly property int radiusLg: 8
}
