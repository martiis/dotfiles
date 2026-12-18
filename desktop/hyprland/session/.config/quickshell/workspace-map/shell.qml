import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Wayland

ShellRoot {
    id: root

    property var workspaces: []
    property int active: 0
    property int selected: 0
    property string outputName: ""
    property var palette: ({})
    property string wallpaper: ""
    property bool opened: false
    property bool closing: false

    function toplevel(address) {
        const normalized = address.toLowerCase().replace(/^0x/, "")
        return Hyprland.toplevels.values.find(item => item.address.toLowerCase().replace(/^0x/, "") === normalized)?.wayland || null
    }

    function colorFor(role, fallback) {
        return palette[role] || fallback
    }

    function choose() {
        if (!workspaces.length) return
        closing = true
        finish.start()
    }

    function returnToOrigin() {
        if (closing) return
        const origin = workspaces.findIndex(workspace => workspace.id === active)
        if (origin < 0) { Qt.quit(); return }
        selected = origin
        choose()
    }

    IpcHandler {
        target: "overview"
        function dismiss(): void { root.returnToOrigin() }
    }

    function dispatch() {
        const workspace = workspaces[selected]
        const bytes = unescape(encodeURIComponent(workspace.selector))
        let escaped = ""
        for (let i = 0; i < bytes.length; i++)
            escaped += "\\" + bytes.charCodeAt(i).toString().padStart(3, "0")
        Quickshell.execDetached(["hyprctl", "dispatch", "hl.dsp.focus({ workspace = \"" + escaped + "\" })"])
        Qt.quit()
    }

    FileView {
        path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/dotfiles-theme/current/palette.css"
        onLoaded: {
            const colors = {}
            const pattern = /@define-color\s+bar_(\w+)\s+(#[0-9a-fA-F]{6})\s*;/g
            let match
            const css = text()
            while ((match = pattern.exec(css)) !== null) colors[match[1]] = match[2]
            root.palette = colors
        }
    }

    FileView {
        path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/dotfiles-theme/current/hyprpaper.conf"
        onLoaded: {
            const match = text().match(/^\s*path = ([^\r\n]+)$/m)
            if (match) root.wallpaper = "file://" + match[1].split("/").map(encodeURIComponent).join("/")
        }
    }

    Timer { id: finish; interval: 220; onTriggered: root.workspaces[root.selected].id === root.active ? Qt.quit() : root.dispatch() }

    Process {
        id: loader
        command: [Quickshell.env("HOME") + "/.local/bin/dotfiles-workspace-map"]
        running: true
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const data = JSON.parse(text)
                    root.outputName = data.monitor
                    root.active = data.active
                    root.workspaces = data.workspaces
                    const index = data.workspaces.findIndex(workspace => workspace.id === data.active)
                    root.selected = Math.max(0, index)
                } catch (error) {
                    console.error("workspace map:", error)
                    Qt.quit()
                }
            }
        }
        onExited: (exitCode, exitStatus) => {
            if (exitCode !== 0) Qt.quit()
        }
    }

    Variants {
        model: Quickshell.screens.filter(screen => screen.name === root.outputName)
        PanelWindow {
            id: panel
            required property var modelData
            screen: modelData
            anchors { top: true; bottom: true; left: true; right: true }
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "dotfiles-workspace-map"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
            color: "transparent"
            property Item originTile

            MultiEffect {
                anchors.fill: parent
                source: panel.originTile
                visible: source !== null
                blurEnabled: true
                blur: 1
                blurMax: 48
                autoPaddingEnabled: false
            }

            Rectangle {
                anchors.fill: parent
                color: "#55000000"
                MouseArea { anchors.fill: parent; onClicked: Qt.quit() }
            }

            Item {
                id: layout
                anchors.fill: parent
                readonly property int columns: Math.max(1, Math.ceil(Math.sqrt(root.workspaces.length)))
                readonly property int rows: Math.ceil(root.workspaces.length / columns)
                readonly property real gap: 12
                Component.onCompleted: keys.forceActiveFocus()

                Grid {
                    id: grid
                    anchors.fill: parent
                    anchors.margins: layout.gap
                    columns: layout.columns
                    spacing: layout.gap
                    Repeater {
                        model: root.workspaces
                        Item {
                            id: cell
                            required property var modelData
                            required property int index
                            width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                            height: (grid.height - grid.spacing * (layout.rows - 1)) / layout.rows
                            z: (index === root.selected && root.closing) || (modelData.id === root.active && !root.opened) ? 2 : 1

                            Rectangle {
                                id: tile
                                Component.onCompleted: if (cell.modelData.id === root.active) panel.originTile = tile
                                readonly property bool expanded: (cell.modelData.id === root.active && !root.opened) || (cell.index === root.selected && root.closing)
                                readonly property point origin: cell.mapToItem(layout, 0, 0)
                                x: expanded ? -origin.x : 0
                                y: expanded ? -origin.y : 0
                                width: expanded ? panel.width : cell.width
                                height: expanded ? panel.height : cell.height
                                color: root.colorFor("bg", "#1e1e2e")
                                clip: true
                                Behavior on x { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
                                Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
                                Behavior on width { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
                                Behavior on height { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }

                                Image { anchors.fill: parent; source: root.wallpaper; fillMode: Image.PreserveAspectCrop }
                                Repeater {
                                    model: cell.modelData.windows
                                    Rectangle {
                                        id: windowPreview
                                        required property var modelData
                                        x: modelData.x * tile.width; y: modelData.y * tile.height
                                        width: modelData.w * tile.width; height: modelData.h * tile.height
                                        visible: width > 1 && height > 1
                                        color: root.colorFor("bg", "#1e1e2e")
                                        clip: true
                                        ScreencopyView {
                                            id: snapshot
                                            anchors.fill: parent
                                            captureSource: root.toplevel(windowPreview.modelData.address)
                                            live: !hasContent
                                        }
                                        Text {
                                            anchors.centerIn: parent
                                            width: parent.width - 8
                                            visible: !snapshot.hasContent
                                            text: windowPreview.modelData.app
                                            textFormat: Text.PlainText
                                            horizontalAlignment: Text.AlignHCenter
                                            color: root.colorFor("text", "#cdd6f4")
                                            font.pixelSize: 10; elide: Text.ElideRight
                                        }
                                    }
                                }
                                Rectangle {
                                    anchors.fill: parent
                                    color: "transparent"
                                    border.width: cell.index === root.selected ? 3 : 1
                                    border.color: cell.index === root.selected ? root.colorFor("accent", "#89b4fa") : root.colorFor("edge", "#585b70")
                                }
                                Rectangle {
                                    x: 8; y: 8
                                    width: badge.implicitWidth + 16; height: badge.implicitHeight + 8
                                    radius: 5; color: root.colorFor("bg", "#1e1e2e")
                                    Text {
                                        id: badge
                                        anchors.centerIn: parent
                                        text: cell.modelData.name
                                        textFormat: Text.PlainText
                                        color: root.colorFor("text", "#cdd6f4")
                                        font.pixelSize: 12; font.bold: true
                                    }
                                }
                                MouseArea { anchors.fill: parent; onClicked: { if (!root.closing) { root.selected = cell.index; root.choose() } } }
                            }
                        }
                    }
                }
                Timer { running: root.workspaces.length > 0 && !root.opened; interval: 50; onTriggered: root.opened = true }
                Item {
                    id: keys
                    focus: true
                    Keys.onPressed: event => {
                        if (root.closing) return
                        if (event.key === Qt.Key_QuoteLeft && (event.modifiers & Qt.MetaModifier)) {
                            if (!event.isAutoRepeat) root.returnToOrigin()
                        } else if (event.key === Qt.Key_Escape) Qt.quit()
                        else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) root.choose()
                        else if (event.key === Qt.Key_Left && root.selected % layout.columns > 0) root.selected--
                        else if (event.key === Qt.Key_Right && root.selected % layout.columns < layout.columns - 1 && root.selected + 1 < root.workspaces.length) root.selected++
                        else if (event.key === Qt.Key_Up && root.selected >= layout.columns) root.selected -= layout.columns
                        else if (event.key === Qt.Key_Down && root.selected + layout.columns < root.workspaces.length) root.selected += layout.columns
                        else return
                        event.accepted = true
                    }
                }
            }
        }
    }
}
