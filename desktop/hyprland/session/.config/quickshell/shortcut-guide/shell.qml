import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root
    property var palette: ({})
    property var shortcuts: []
    property string outputName: ""
    property string errorMessage: ""
    property bool loading: true
    property string query: ""
    readonly property var filtered: shortcuts.filter(row =>
        (row.chord + " " + row.description + " " + row.category).toLowerCase().includes(query.toLowerCase()))
    function colorFor(role, fallback) { return palette[role] || fallback }

    FileView {
        path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/dotfiles-theme/current/quick-settings.css"
        onLoaded: {
            const colors = {}
            const pattern = /@define-color\s+bar_(\w+)\s+(#[0-9a-fA-F]{6})\s*;/g
            let match
            const css = text()
            while ((match = pattern.exec(css)) !== null) colors[match[1]] = match[2]
            root.palette = colors
        }
    }
    Process {
        command: [Quickshell.env("HOME") + "/.local/bin/dotfiles-shortcuts", "--json"]
        running: true
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const data = JSON.parse(text)
                    root.outputName = data.monitor
                    root.shortcuts = data.shortcuts
                    root.errorMessage = data.error
                } catch (error) { root.errorMessage = "Shortcuts unavailable" }
                root.loading = false
            }
        }
        onExited: exitCode => { if (exitCode !== 0) { root.errorMessage = "Shortcuts unavailable"; root.loading = false } }
    }
    Variants {
        model: {
            const screens = Quickshell.screens
            const focused = screens.find(screen => screen.name === root.outputName)
            return focused ? [focused] : screens.length ? [screens[0]] : []
        }
        PanelWindow {
            id: panel
            required property var modelData
            screen: modelData
            anchors { top: true; bottom: true; left: true; right: true }
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "dotfiles-shortcut-guide"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
            color: "transparent"
            MouseArea { anchors.fill: parent; onClicked: Qt.quit() }
            Rectangle {
                id: card
                anchors.centerIn: parent
                width: Math.min(680, parent.width - 32); height: Math.min(600, parent.height - 32)
                color: root.colorFor("bg", "#1e1e2e")
                border.width: 2; border.color: root.colorFor("accent", "#b4befe")
                MouseArea { anchors.fill: parent; onClicked: mouse => mouse.accepted = true }
                ColumnLayout {
                    anchors.fill: parent; anchors.margins: 16; spacing: 8
                    Text { text: "Shortcuts"; color: root.colorFor("text", "#cdd6f4"); font.family: "MesloLGS Nerd Font"; font.pixelSize: 18; font.bold: true }
                    TextField {
                        id: search
                        Layout.fillWidth: true; Layout.minimumHeight: 44
                        leftPadding: 14; rightPadding: 14
                        topPadding: 10; bottomPadding: 10
                        verticalAlignment: TextInput.AlignVCenter
                        placeholderText: "Search shortcuts"
                        color: root.colorFor("text", "#cdd6f4"); placeholderTextColor: root.colorFor("muted", "#bac2de")
                        font.family: "MesloLGS Nerd Font"; font.pixelSize: 14
                        background: Rectangle { radius: 10; color: root.colorFor("edge", "#313244") }
                        onTextChanged: { root.query = text; list.currentIndex = 0 }
                        Component.onCompleted: forceActiveFocus()
                        Keys.onPressed: event => {
                            if (event.key === Qt.Key_Escape || event.key === Qt.Key_Return || event.key === Qt.Key_Enter) Qt.quit()
                            else if (event.key === Qt.Key_Up) list.currentIndex = Math.max(0, list.currentIndex - 1)
                            else if (event.key === Qt.Key_Down) list.currentIndex = Math.min(list.count - 1, list.currentIndex + 1)
                            else return
                            event.accepted = true
                        }
                    }
                    Item {
                        Layout.fillWidth: true; Layout.fillHeight: true
                        Text {
                            anchors.centerIn: parent
                            visible: root.loading || root.errorMessage !== "" || root.filtered.length === 0
                            text: root.loading ? "Loading shortcuts..." : root.errorMessage !== "" ? root.errorMessage : root.shortcuts.length === 0 ? "No shortcuts available" : "No results. Clear the search to show shortcuts."
                            color: root.colorFor("muted", "#bac2de"); font.family: "MesloLGS Nerd Font"; font.pixelSize: 14
                        }
                        ListView {
                            id: list
                            anchors.fill: parent; clip: true
                            model: root.filtered
                            section.property: "category"
                            section.delegate: Text {
                                required property string section
                                width: list.width; height: 32; verticalAlignment: Text.AlignVCenter
                                text: section; textFormat: Text.PlainText
                                color: root.colorFor("muted", "#bac2de"); font.family: "MesloLGS Nerd Font"; font.pixelSize: 14; font.bold: true
                            }
                            delegate: Rectangle {
                                required property var modelData
                                required property int index
                                width: list.width; height: 38; radius: 8
                                color: index === list.currentIndex ? root.colorFor("edge", "#313244") : "transparent"
                                RowLayout {
                                    anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 12
                                    Text { Layout.fillWidth: true; text: modelData.description; textFormat: Text.PlainText; elide: Text.ElideRight; color: root.colorFor("text", "#cdd6f4"); font.family: "MesloLGS Nerd Font"; font.pixelSize: 14 }
                                    Text { Layout.maximumWidth: list.width * 0.45; text: modelData.chord; textFormat: Text.PlainText; elide: Text.ElideRight; color: root.colorFor("accent", "#b4befe"); font.family: "MesloLGS Nerd Font"; font.pixelSize: 14 }
                                }
                                MouseArea { anchors.fill: parent; onClicked: { list.currentIndex = index; search.forceActiveFocus() } }
                            }
                            ScrollBar.vertical: ScrollBar { }
                        }
                    }
                    Text { text: "↑↓ Navigate   Enter / Esc Close"; color: root.colorFor("muted", "#bac2de"); font.family: "MesloLGS Nerd Font"; font.pixelSize: 12 }
                }
            }
        }
    }
}
