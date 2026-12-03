import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

Window {
    id: root
    Loader { id: themeLoader; source: "Theme.qml" }
    property alias theme: themeLoader.item

    width: 1400; height: 850
    minimumWidth: 1000; minimumHeight: 650
    visible: true
    title: "Forgehand Control Center — Native Desktop Client"
    color: theme ? theme.background : "#000000"

    property string currentProject: "growth-engine"
    property string currentAgent: "conductor"
    property bool approvalModalVisible: false
    property bool killModalVisible: false

    // TOP BAR
    Rectangle {
        id: topBar
        width: parent.width; height: 48
        color: theme ? theme.surface : "#0a0a0a"
        border.color: theme ? theme.border : "#262626"; border.width: 1
        z: 10

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 16; anchors.rightMargin: 16
            spacing: 12

            RowLayout {
                spacing: 6
                Rectangle { width: 8; height: 8; radius: 4; color: theme ? theme.border : "#262626" }
                Rectangle { width: 8; height: 8; radius: 4; color: theme ? theme.border : "#262626" }
                Rectangle { width: 8; height: 8; radius: 4; color: theme ? theme.border : "#262626" }
                Item { width: 8 }
                Label {
                    text: "FORGEHAND"
                    font.bold: true
                    font.pixelSize: 12
                    color: theme ? theme.textPrimary : "#ffffff"
                }
                Label { text: "/"; color: theme ? theme.textMuted : "#525252" }
                Label {
                    text: root.currentProject
                    font.pixelSize: 12
                    color: theme ? theme.textSecondary : "#a3a3a3"
                }
            }

            Item { Layout.fillWidth: true }

            Button {
                height: 28
                onClicked: root.killModalVisible = true
                background: Rectangle {
                    color: theme ? theme.textPrimary : "#ffffff"
                    radius: 4
                }
                contentItem: Text {
                    text: "KILL SWITCH"
                    font.bold: true
                    font.pixelSize: 10
                    color: theme ? theme.background : "#000000"
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    leftPadding: 10; rightPadding: 10
                }
            }
        }
    }

    // MAIN 3-COLUMN BODY
    RowLayout {
        anchors.top: topBar.bottom
        anchors.bottom: statusBar.top
        anchors.left: parent.left
        anchors.right: parent.right
        spacing: 0

        // 1. LEFT SIDEBAR
        Rectangle {
            Layout.preferredWidth: 280
            Layout.fillHeight: true
            color: theme ? theme.surface : "#0a0a0a"
            border.color: theme ? theme.border : "#262626"
            border.width: 1

            ColumnLayout {
                anchors.fill: parent
                spacing: 0

                // Header
                Rectangle {
                    Layout.fillWidth: true; height: 40
                    color: "transparent"
                    border.color: theme ? theme.border : "#262626"; border.width: 1

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 12; anchors.rightMargin: 12
                        Label {
                            text: "PROJECTS & SPACES"
                            font.pixelSize: 10; font.bold: true
                            color: theme ? theme.textMuted : "#525252"
                        }
                    }
                }

                // Agents List
                ScrollView {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    clip: true

                    ColumnLayout {
                        width: parent.width
                        spacing: 8

                        Item { height: 4 }

                        Label {
                            text: "  growth-engine"
                            font.bold: true; font.pixelSize: 12
                            color: theme ? theme.textPrimary : "#ffffff"
                        }

                        Repeater {
                            model: [
                                { name: "Conductor (Lead)", id: "conductor" },
                                { name: "Social Campaigner", id: "social" },
                                { name: "Security Warden", id: "security" }
                            ]
                            delegate: ItemDelegate {
                                width: parent.width; height: 32
                                onClicked: root.currentAgent = modelData.id
                                background: Rectangle {
                                    color: (root.currentAgent === modelData.id) ? (theme ? theme.panel : "#141414") : "transparent"
                                    radius: 4
                                }
                                contentItem: RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 16; anchors.rightMargin: 12
                                    Rectangle {
                                        width: 6; height: 6; radius: 3
                                        color: theme ? theme.textPrimary : "#ffffff"
                                    }
                                    Label {
                                        text: modelData.name
                                        font.pixelSize: 12
                                        color: (root.currentAgent === modelData.id) ? (theme ? theme.textPrimary : "#ffffff") : (theme ? theme.textSecondary : "#a3a3a3")
                                        Layout.fillWidth: true
                                    }
                                }
                            }
                        }
                    }
                }

                // Approval Box
                Rectangle {
                    Layout.fillWidth: true; height: 70
                    color: theme ? theme.background : "#000000"
                    border.color: theme ? theme.border : "#262626"; border.width: 1

                    MouseArea {
                        anchors.fill: parent
                        onClicked: root.approvalModalVisible = true
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 8
                            RowLayout {
                                Label { text: "APPROVAL INBOX"; font.pixelSize: 10; font.bold: true; color: theme ? theme.textMuted : "#525252" }
                                Item { Layout.fillWidth: true }
                                Rectangle {
                                    width: 16; height: 16; radius: 8; color: theme ? theme.textPrimary : "#ffffff"
                                    Label { anchors.centerIn: parent; text: "1"; font.pixelSize: 9; font.bold: true; color: theme ? theme.background : "#000000" }
                                }
                            }
                            Label { text: "POST /v1/x/posts (OAuth)"; font.pixelSize: 11; color: theme ? theme.textPrimary : "#ffffff" }
                        }
                    }
                }
            }
        }

        // 2. CENTER WORKSPACE
        Rectangle {
            Layout.fillWidth: true; Layout.fillHeight: true
            color: theme ? theme.background : "#000000"

            ColumnLayout {
                anchors.fill: parent; spacing: 0

                // Header
                Rectangle {
                    Layout.fillWidth: true; height: 70
                    color: theme ? theme.surface : "#0a0a0a"
                    border.color: theme ? theme.border : "#262626"; border.width: 1

                    RowLayout {
                        anchors.fill: parent; anchors.margins: 16
                        ColumnLayout {
                            spacing: 2
                            Label { text: "Conductor (Lead Agent)"; font.pixelSize: 16; font.bold: true; color: theme ? theme.textPrimary : "#ffffff" }
                            Label { text: "Orchestrating growth engine tasks via local subagents."; font.pixelSize: 11; color: theme ? theme.textSecondary : "#a3a3a3" }
                        }
                        Item { Layout.fillWidth: true }
                        Button {
                            text: "Review Approvals (1)"
                            onClicked: root.approvalModalVisible = true
                            background: Rectangle { color: theme ? theme.panel : "#141414"; border.color: theme ? theme.border : "#262626"; border.width: 1; radius: 4 }
                            contentItem: Text { text: "Review Approvals (1)"; font.pixelSize: 11; font.bold: true; color: theme ? theme.textPrimary : "#ffffff"; leftPadding: 8; rightPadding: 8 }
                        }
                    }
                }

                // Task Timeline
                ScrollView {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    clip: true

                    ColumnLayout {
                        width: parent.width; spacing: 16
                        Item { height: 4 }

                        Rectangle {
                            Layout.fillWidth: true; height: 100
                            Layout.leftMargin: 16; Layout.rightMargin: 16
                            color: theme ? theme.surface : "#0a0a0a"
                            border.color: theme ? theme.border : "#262626"; border.width: 1; radius: 6

                            ColumnLayout {
                                anchors.fill: parent; anchors.margins: 12
                                Label { text: "1. Niche Analysis & Dataset Compilation"; font.bold: true; font.pixelSize: 12; color: theme ? theme.textPrimary : "#ffffff" }
                                Label { text: "Analyzed target market positioning and gathered key audience segments."; font.pixelSize: 11; color: theme ? theme.textSecondary : "#a3a3a3" }
                                Rectangle {
                                    Layout.fillWidth: true; height: 24
                                    color: theme ? theme.background : "#000000"
                                    border.color: theme ? theme.border : "#262626"; border.width: 1; radius: 4
                                    Text { anchors.centerIn: parent; text: "$ python3 -m forgehand_growth.cli niche --analyze"; font.pixelSize: 10; color: theme ? theme.textMuted : "#525252" }
                                }
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true; height: 120
                            Layout.leftMargin: 16; Layout.rightMargin: 16
                            color: theme ? theme.surface : "#0a0a0a"
                            border.color: theme ? theme.textPrimary : "#ffffff"; border.width: 1; radius: 6

                            ColumnLayout {
                                anchors.fill: parent; anchors.margins: 12
                                Label { text: "2. Generate Execution Plan & Social Hooks (Running)"; font.bold: true; font.pixelSize: 12; color: theme ? theme.textPrimary : "#ffffff" }
                                Label { text: "Synthesizing content hooks and campaign timeline. Intercepted outbound X/Twitter API call."; font.pixelSize: 11; color: theme ? theme.textSecondary : "#a3a3a3" }
                                Rectangle {
                                    Layout.fillWidth: true; height: 32
                                    color: theme ? theme.background : "#000000"
                                    border.color: theme ? theme.border : "#262626"; border.width: 1; radius: 4
                                    Text { anchors.centerIn: parent; text: "[HALT] Awaiting human verification in approval inbox."; font.pixelSize: 10; color: theme ? theme.textPrimary : "#ffffff" }
                                }
                            }
                        }
                    }
                }
            }
        }

        // 3. RIGHT DETAILS PANEL
        Rectangle {
            Layout.preferredWidth: 320; Layout.fillHeight: true
            color: theme ? theme.surface : "#0a0a0a"
            border.color: theme ? theme.border : "#262626"; border.width: 1

            ColumnLayout {
                anchors.fill: parent; spacing: 0

                Rectangle {
                    Layout.fillWidth: true; height: 40
                    color: "transparent"
                    border.color: theme ? theme.border : "#262626"; border.width: 1
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 12
                        Label { text: "TELEMETRY & WARDEN"; font.pixelSize: 10; font.bold: true; color: theme ? theme.textMuted : "#525252" }
                    }
                }

                ScrollView {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    clip: true

                    ColumnLayout {
                        width: parent.width; spacing: 12
                        Item { height: 4 }

                        Label { text: "  Tokens Used: 42.8k"; font.pixelSize: 11; color: theme ? theme.textSecondary : "#a3a3a3" }
                        Label { text: "  Estimated Cost: $0.128"; font.pixelSize: 11; color: theme ? theme.textSecondary : "#a3a3a3" }
                        Label { text: "  Warden Checks: 14 Pass / 1 Intercept"; font.pixelSize: 11; color: theme ? theme.textSecondary : "#a3a3a3" }

                        Rectangle {
                            Layout.fillWidth: true; height: 100
                            Layout.leftMargin: 12; Layout.rightMargin: 12
                            color: theme ? theme.background : "#000000"
                            border.color: theme ? theme.border : "#262626"; border.width: 1; radius: 4

                            ColumnLayout {
                                anchors.fill: parent; anchors.margins: 8
                                Label { text: "WARDEN POLICY"; font.pixelSize: 9; font.bold: true; color: theme ? theme.textMuted : "#525252" }
                                Text {
                                    text: "• Network: Deny all unlisted\n• Files: Local sandbox only\n• External APIs: Explicit OAuth approval"
                                    font.pixelSize: 10; color: theme ? theme.textSecondary : "#a3a3a3"
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // BOTTOM STATUS BAR
    Rectangle {
        id: statusBar
        anchors.bottom: parent.bottom
        width: parent.width; height: 28
        color: theme ? theme.surface : "#0a0a0a"
        border.color: theme ? theme.border : "#262626"; border.width: 1
        z: 10

        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12
            Rectangle { width: 6; height: 6; radius: 3; color: theme ? theme.textPrimary : "#ffffff" }
            Label { text: "Daemon: Connected"; font.pixelSize: 10; color: theme ? theme.textSecondary : "#a3a3a3" }
            Item { Layout.fillWidth: true }
            Label { text: "Warden Enforcing"; font.pixelSize: 10; font.bold: true; color: theme ? theme.textPrimary : "#ffffff" }
        }
    }

    // APPROVAL MODAL
    Rectangle {
        anchors.fill: parent
        color: "#cc000000"
        visible: root.approvalModalVisible
        z: 100

        MouseArea { anchors.fill: parent }

        Rectangle {
            width: 400; height: 220
            anchors.centerIn: parent
            color: theme ? theme.surface : "#0a0a0a"
            border.color: theme ? theme.textPrimary : "#ffffff"; border.width: 1; radius: 6

            ColumnLayout {
                anchors.fill: parent; anchors.margins: 16
                Label { text: "Action Approval Required"; font.bold: true; font.pixelSize: 14; color: theme ? theme.textPrimary : "#ffffff" }
                Label { text: "Social Campaigner attempts to POST to X API. Approve this action?"; font.pixelSize: 11; color: theme ? theme.textSecondary : "#a3a3a3"; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Item { Layout.fillHeight: true }
                RowLayout {
                    Item { Layout.fillWidth: true }
                    Button {
                        text: "Deny"
                        onClicked: root.approvalModalVisible = false
                        background: Rectangle { color: theme ? theme.panel : "#141414"; border.color: theme ? theme.border : "#262626"; border.width: 1; radius: 4 }
                        contentItem: Text { text: "Deny"; font.pixelSize: 11; color: theme ? theme.textPrimary : "#ffffff"; leftPadding: 12; rightPadding: 12 }
                    }
                    Button {
                        text: "Approve"
                        onClicked: root.approvalModalVisible = false
                        background: Rectangle { color: theme ? theme.textPrimary : "#ffffff"; radius: 4 }
                        contentItem: Text { text: "Approve"; font.pixelSize: 11; font.bold: true; color: theme ? theme.background : "#000000"; leftPadding: 12; rightPadding: 12 }
                    }
                }
            }
        }
    }

    // KILL SWITCH MODAL
    Rectangle {
        anchors.fill: parent
        color: "#cc000000"
        visible: root.killModalVisible
        z: 100

        MouseArea { anchors.fill: parent }

        Rectangle {
            width: 360; height: 180
            anchors.centerIn: parent
            color: theme ? theme.surface : "#0a0a0a"
            border.color: theme ? theme.textPrimary : "#ffffff"; border.width: 1; radius: 6

            ColumnLayout {
                anchors.fill: parent; anchors.margins: 16
                Label { text: "EMERGENCY HALT"; font.bold: true; font.pixelSize: 14; color: theme ? theme.textPrimary : "#ffffff" }
                Label { text: "Immediately halt all active agent threads and lock sockets?"; font.pixelSize: 11; color: theme ? theme.textSecondary : "#a3a3a3"; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Item { Layout.fillHeight: true }
                RowLayout {
                    Item { Layout.fillWidth: true }
                    Button {
                        text: "Cancel"
                        onClicked: root.killModalVisible = false
                        background: Rectangle { color: theme ? theme.panel : "#141414"; border.color: theme ? theme.border : "#262626"; border.width: 1; radius: 4 }
                        contentItem: Text { text: "Cancel"; font.pixelSize: 11; color: theme ? theme.textPrimary : "#ffffff"; leftPadding: 12; rightPadding: 12 }
                    }
                    Button {
                        text: "Halt All"
                        onClicked: root.killModalVisible = false
                        background: Rectangle { color: theme ? theme.textPrimary : "#ffffff"; radius: 4 }
                        contentItem: Text { text: "Halt All"; font.pixelSize: 11; font.bold: true; color: theme ? theme.background : "#000000"; leftPadding: 12; rightPadding: 12 }
                    }
                }
            }
        }
    }
}
