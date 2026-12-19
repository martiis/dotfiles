import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root
    property var palette: ({})
    property var profiles: []
    property string activeProfile: ""
    property bool awake: false
    property bool awakeReady: false
    property var powerOrigin: null
    property string requestedProfile: ""
    property bool bluetoothAvailable: false
    property string pendingAction: ""
    property string pendingLabel: ""
    property string errorMessage: ""
    readonly property string bin: Quickshell.env("HOME") + "/.local/bin/"
    function colorFor(role, fallback) { return palette[role] || fallback }
    function cancelPower() { pendingAction = ""; pendingLabel = ""; errorMessage = ""; if (powerOrigin) powerOrigin.forceActiveFocus() }

    IpcHandler { target: "quickSettings"; function dismiss() { Qt.quit() } }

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
        command: ["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]
        running: true
        stdout: StdioCollector { onStreamFinished: {
            const match = text.match(/Volume:\s*([0-9.]+)/)
            if (match) { volume.value = Math.round(Number(match[1]) * 100); volume.enabled = true }
        } }
    }
    Process {
        command: ["brightnessctl", "--class=backlight", "-m"]
        running: true
        stdout: StdioCollector { onStreamFinished: {
            const match = text.match(/,(\d+)%/)
            if (match) { brightness.value = Number(match[1]); brightness.enabled = true }
        } }
    }
    Process {
        command: ["busctl", "--system", "--json=short", "--timeout=250ms", "call", "org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles", "org.freedesktop.DBus.Properties", "GetAll", "s", "org.freedesktop.UPower.PowerProfiles"]
        running: true
        stdout: StdioCollector { onStreamFinished: {
            try {
                const properties = JSON.parse(text).data[0]
                root.activeProfile = properties.ActiveProfile.data
                root.profiles = properties.Profiles.data.map(entry => entry.Profile.data).reverse()
            } catch (error) { root.profiles = [] }
        } }
    }
    Process {
        command: ["systemctl", "--user", "is-active", "--quiet", "dotfiles-keep-awake.service"]
        running: true
        onExited: exitCode => { root.awake = exitCode === 0; root.awakeReady = true }
    }
    Process {
        command: ["sh", "-c", "command -v bluetui"]
        running: true
        onExited: exitCode => root.bluetoothAvailable = exitCode === 0
    }
    Process { id: volumeWrite; onExited: { if (volumeTimer.pending) volumeTimer.restart() } }
    Process { id: brightnessWrite; onExited: { if (brightnessTimer.pending) brightnessTimer.restart() } }
    Process {
        id: profileWrite
        onExited: exitCode => {
            if (exitCode === 0) root.activeProfile = root.requestedProfile
            else root.errorMessage = "Could not change power profile"
        }
    }
    Process {
        id: awakeWrite
        onExited: exitCode => {
            if (exitCode === 0) root.awake = !root.awake
            else root.errorMessage = "Could not change Keep Awake"
        }
    }
    Process {
        id: powerWrite
        onExited: exitCode => {
            if (exitCode === 0) Qt.quit()
            else root.errorMessage = "Action failed"
        }
    }
    Timer {
        id: volumeTimer; interval: 100; property bool pending: false
        onTriggered: { pending = true; if (volumeWrite.running) return; pending = false; volumeWrite.command = ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", Math.round(volume.value) + "%"]; volumeWrite.running = true }
    }
    Timer {
        id: brightnessTimer; interval: 100; property bool pending: false
        onTriggered: { pending = true; if (brightnessWrite.running) return; pending = false; brightnessWrite.command = ["brightnessctl", "--class=backlight", "set", Math.max(1, Math.round(brightness.value)) + "%"]; brightnessWrite.running = true }
    }

    component SectionTitle: Text {
        Layout.topMargin: 8
        color: root.colorFor("muted", "#bac2de")
        font.family: "MesloLGS Nerd Font"; font.pixelSize: 14; font.bold: true
    }
    component SliderValue: Text {
        id: valueLabel
        Layout.preferredWidth: implicitWidth < metrics.advanceWidth ? metrics.advanceWidth : implicitWidth
        horizontalAlignment: Text.AlignRight
        color: root.colorFor("muted", "#bac2de")
        font.family: "MesloLGS Nerd Font"; font.pixelSize: 14
        TextMetrics { id: metrics; font: valueLabel.font; text: "100%" }
    }
    component ActionButton: Button {
        id: control
        property bool selected: false
        property bool destructive: false
        implicitHeight: 34
        font.family: "MesloLGS Nerd Font"; font.pixelSize: 14
        contentItem: Text {
            text: control.text; color: control.selected ? root.colorFor("bg", "#1e1e2e") : control.enabled ? root.colorFor("text", "#cdd6f4") : root.colorFor("muted", "#bac2de")
            font: control.font; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        background: Rectangle {
            radius: 10
            color: control.selected ? root.colorFor("accent", "#b4befe") : control.hovered ? Qt.lighter(root.colorFor("edge", "#313244"), 1.15) : root.colorFor("edge", "#313244")
            border.width: control.selected || control.destructive || control.activeFocus ? 2 : 0
            border.color: control.activeFocus && control.selected ? root.colorFor("text", "#cdd6f4") : control.destructive ? root.colorFor("alert", "#f38ba8") : root.colorFor("accent", "#b4befe")
        }
    }
    component SettingSlider: Slider {
        id: control
        from: 0; to: 100; stepSize: 1; enabled: false
        Layout.fillWidth: true
        background: Rectangle {
            x: control.leftPadding; y: control.topPadding + (control.availableHeight - height) / 2
            width: control.availableWidth; height: 6; radius: 3; color: root.colorFor("bg", "#1e1e2e")
            Rectangle { width: control.visualPosition * parent.width; height: parent.height; radius: 3; color: root.colorFor("accent", "#b4befe") }
        }
        handle: Rectangle {
            x: control.leftPadding + control.visualPosition * (control.availableWidth - width)
            y: control.topPadding + (control.availableHeight - height) / 2
            width: 14; height: 14; radius: 7; color: root.colorFor("text", "#cdd6f4")
            border.width: control.activeFocus ? 3 : 0; border.color: root.colorFor("accent", "#b4befe")
        }
    }
    PanelWindow {
        anchors { top: true; bottom: true; left: true; right: true }
        exclusionMode: ExclusionMode.Normal
        WlrLayershell.namespace: "dotfiles-quick-settings"
        WlrLayershell.layer: WlrLayer.Top
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.OnDemand
        color: "transparent"
        MouseArea { anchors.fill: parent; onClicked: Qt.quit() }
        Rectangle {
            id: card
            anchors { top: parent.top; right: parent.right; margins: 8 }
            width: Math.min(388, parent.width - 16); height: content.implicitHeight + 32
            radius: 16; color: root.colorFor("bg", "#1e1e2e"); border.color: root.colorFor("edge", "#313244")
            MouseArea { anchors.fill: parent; onClicked: mouse => mouse.accepted = true }
            ColumnLayout {
                id: content
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
                spacing: 8
                Text { text: "Quick Settings"; color: root.colorFor("text", "#cdd6f4"); font.family: "MesloLGS Nerd Font"; font.pixelSize: 18; font.bold: true }
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: 40; radius: 10; color: root.colorFor("edge", "#313244")
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 8; spacing: 8
                        Text { text: "Volume"; Layout.preferredWidth: brightnessLabel.implicitWidth; color: root.colorFor("text", "#cdd6f4"); font.family: "MesloLGS Nerd Font"; font.pixelSize: 14 }
                        SettingSlider { id: volume; onMoved: volumeTimer.restart() }
                        SliderValue { text: volume.enabled ? Math.round(volume.value) + "%" : "--" }
                    }
                }
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: 40; radius: 10; color: root.colorFor("edge", "#313244")
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 8; spacing: 8
                        Text { id: brightnessLabel; text: "Brightness"; color: root.colorFor("text", "#cdd6f4"); font.family: "MesloLGS Nerd Font"; font.pixelSize: 14 }
                        SettingSlider { id: brightness; onMoved: brightnessTimer.restart() }
                        SliderValue { text: brightness.enabled ? Math.round(brightness.value) + "%" : "--" }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    ActionButton {
                        text: !root.awakeReady ? "Keep Awake" : root.awake ? "Keep Awake: On" : "Keep Awake: Off"; selected: root.awake; enabled: root.awakeReady && !awakeWrite.running; Layout.fillWidth: true
                        onClicked: {
                            root.errorMessage = ""
                            awakeWrite.command = root.awake ? ["systemctl", "--user", "stop", "dotfiles-keep-awake.service"] : ["systemd-run", "--user", "--collect", "--unit=dotfiles-keep-awake", "--property=PartOf=graphical-session.target", "systemd-inhibit", "--what=idle", "--mode=block", "sleep", "infinity"]
                            awakeWrite.running = true
                        }
                    }
                    ActionButton {
                        text: "Open Bluetooth"; enabled: root.bluetoothAvailable; Layout.fillWidth: true
                        onClicked: { Quickshell.execDetached([root.bin + "dotfiles-float-tui", "dotfiles-bluetooth", "Bluetooth", "bluetui"]); Qt.quit() }
                    }
                }
                SectionTitle { text: "Power profile"; }
                RowLayout {
                    Layout.fillWidth: true; spacing: 6
                    ActionButton { visible: root.profiles.length === 0; enabled: false; text: "Unavailable"; Layout.fillWidth: true }
                    Repeater {
                        model: root.profiles
                        ActionButton {
                            required property string modelData
                            Layout.fillWidth: true
                            text: modelData.split("-").map(part => part.charAt(0).toUpperCase() + part.slice(1)).join(" ")
                            selected: modelData === root.activeProfile
                            enabled: !profileWrite.running
                            onClicked: { root.errorMessage = ""; root.requestedProfile = modelData; profileWrite.command = ["powerprofilesctl", "set", modelData]; profileWrite.running = true }
                        }
                    }
                }
                SectionTitle { text: "Session actions" }
                RowLayout {
                    Layout.fillWidth: true; spacing: 6
                    Repeater {
                        model: [{label: "Suspend", action: "Suspend"}, {label: "Log Out", action: "Logout"}, {label: "Restart", action: "Restart"}, {label: "Shut Down", action: "Shutdown"}]
                        ActionButton {
                            id: powerButton
                            required property var modelData
                            Layout.fillWidth: true; Layout.preferredWidth: 1; text: modelData.label
                            onClicked: { root.powerOrigin = powerButton; root.pendingLabel = modelData.label; root.pendingAction = modelData.action; root.errorMessage = ""; cancel.forceActiveFocus() }
                        }
                    }
                }
                RowLayout {
                    visible: root.pendingAction !== ""; Layout.fillWidth: true; spacing: 6
                    Text { text: root.errorMessage || root.pendingLabel + "?"; color: root.colorFor("text", "#cdd6f4"); Layout.fillWidth: true; font.pixelSize: 14 }
                    ActionButton { id: cancel; text: "Cancel"; onClicked: root.cancelPower() }
                    ActionButton { text: root.pendingLabel; destructive: true; enabled: !powerWrite.running; onClicked: { powerWrite.command = [root.bin + "dotfiles-hypr-power", root.pendingAction]; powerWrite.running = true } }
                }
                Text { visible: root.errorMessage !== "" && root.pendingAction === ""; text: root.errorMessage; color: root.colorFor("alert", "#f38ba8"); font.pixelSize: 14 }
            }
            Shortcut { sequence: "Escape"; onActivated: { if (root.pendingAction !== "") root.cancelPower(); else Qt.quit() } }
        }
    }
}
