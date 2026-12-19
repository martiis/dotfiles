pragma ComponentBehavior: Bound
import QtQuick
import "Scenes.js" as Scenes
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root

    property var palette: ({})
    readonly property string dome: [
        "    +                      .", "                   __/|", "               ___/__/     +",
        "  .       .---'   /'-. ", "        .'    .-'/    '.", "       /_____/__/_______\\",
        "       |  []   []   []  |", "       |       __       |", "    ___|______|  |______|___"
    ].join("\n")
    readonly property string artwork: {
        const source = customArt.text().trim() ? customArt.text() : dome
        const rows = source.replace(/\r\n/g, "\n").replace(/^(?:[ \t]*\n)+|\s+$/g, "").split("\n")
        const margin = Math.min(...rows.filter(row => row.trim()).map(row => row.search(/\S/)))
        return rows.map(row => row.slice(margin).replace(/\s+$/, "")).join("\n")
    }
    property bool settled: false
    readonly property var lines: artwork.split("\n")
    readonly property int columns: lines.reduce((n, line) => Math.max(n, line.length), 72)
    readonly property int rows: Math.max(24, lines.length)
    readonly property bool archMeme: /\bi use arch btw\b/i.test(artwork)
    property string frame: ""

    FileView {
        path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/dotfiles-theme/current/palette.css"
        onLoaded: {
            const colors = {}
            const pattern = /@define-color\s+bar_(\w+)\s+(#[0-9a-fA-F]{6})\s*;/g
            const css = text()
            let match
            while ((match = pattern.exec(css)) !== null) colors[match[1]] = match[2]
            root.palette = colors
        }
    }

    FileView {
        id: customArt
        path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/dotfiles/screensaver.txt"
        blockLoading: true
        printErrors: false
    }

    Process {
        id: effect
        command: ["bash", "-c", "art=$1; shift; exec \"$@\" <<< \"$art\"", "screensaver", root.artwork,
                  (Quickshell.env("PIPX_BIN_DIR") || Quickshell.env("HOME") + "/.local/bin") + "/tte",
                  "--no-color", "--ignore-terminal-dimensions", "--anchor-text", "c", "--frame-rate", "30",
                  "--canvas-width", String(root.columns), "--canvas-height", String(root.rows),
                  "expand", "--movement-speed", "0.8", "--expand-easing", "OUT_CUBIC"]
        running: true
        stdout: SplitParser {
            splitMarker: "\u001b8"
            onRead: data => {
                if (data.startsWith("\u001b7")) root.frame = data.replace(/\x1b(?:\[[0-9;?]*[A-Za-z]|7)/g, "").replace(/\n$/, "")
            }
        }
        onExited: (code, status) => {
            if (code !== 0) { console.error("Screensaver effect exited:", code); Qt.quit() }
            else if (root.archMeme) root.settled = true
            else nextEffect.start()
        }
    }
    Timer { id: nextEffect; interval: 3000; onTriggered: effect.running = true }

    Variants {
        model: Quickshell.screens
        PanelWindow {
            required property var modelData
            screen: modelData
            anchors { top: true; bottom: true; left: true; right: true }
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "dotfiles-screensaver"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
            color: root.palette.bg || "#1e1e2e"

            Item {
                id: sky
                anchors.fill: parent
                focus: true
                Keys.onPressed: event => { event.accepted = true; Qt.quit() }
                readonly property double started: Date.now()
                Text {
                    anchors.centerIn: parent
                    text: root.settled ? root.artwork : root.frame
                    textFormat: Text.PlainText
                    color: root.palette.accent || "#89b4fa"
                    font.family: "monospace"
                    font.pixelSize: Math.max(1, Math.floor(Math.min(40, sky.width / (root.columns * 0.62), Math.min(sky.height / (root.rows * 1.25), root.archMeme ? sky.height * 0.40 / (root.lines.length * 1.25) : Infinity))))
                }
                Column {
                    id: arcade
                    visible: root.archMeme
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: sky.height * 0.72
                    spacing: Math.round(typeSize * 0.3)
                    readonly property int typeSize: Math.max(1, Math.min(24, Math.floor(sky.width / 27), Math.floor(sky.height / 38)))
                    readonly property var transactions: [
                        ["-S modesty", "error: target not found: modesty"],
                        ["-R btw", "error: removing btw breaks i-use-arch"],
                        ["-S grass", "optional dependency: outside"]
                    ]
                    property int tick: 0
                    property int run: 0
                    property string scene: ""
                    property var remaining: []
                    readonly property int beat: scene === "pong" ? tick : tick % 68
                    readonly property var transaction: transactions[run % transactions.length]
                    function nextScene() {
                        if (!remaining.length) remaining = ["pacman", "pong"].concat(Object.keys(Scenes.titles))
                        const choices = remaining.filter(name => name !== scene)
                        const pick = choices[Math.floor(Math.random() * choices.length)]
                        scene = pick
                        remaining = remaining.filter(name => name !== pick)
                        if (pick === "pacman") run = 0
                    }
                    Component.onCompleted: nextScene()
                    function gameFrame() {
                        const board = Array.from({length: 6}, () => Array(36).fill(" "))
                        function put(row, col, glyphs) {
                            for (let i = Math.max(0, -col); i < glyphs.length && col + i < board[row].length; i++)
                                board[row][col+i] = glyphs[i]
                        }
                        if (scene === "pong") {
                            const phase = beat % 32
                            const x = 2 + 2 * Math.min(phase, 32 - phase)
                            const y = Math.abs((beat + 2) % 10 - 5)
                            const paddle = Math.min(3, Math.max(0, y - 1))
                            for (let row = 0; row < 6; row++) {
                                put(row, 18, row % 2 ? ":" : " ")
                                const near = row >= paddle && row < paddle + 3
                                const idle = row > 0 && row < 4
                                if (x < 18 ? near : idle) put(row, 0, "|")
                                if (x >= 18 ? near : idle) put(row, 35, "|")
                            }
                            put(y, x, "o")
                        } else Scenes.draw(scene, tick, put)
                        return board.map(row => row.join("")).join("\n")
                    }
                    readonly property int eaten: Math.min(32, beat)
                    readonly property color ink: root.palette.accent || "#89b4fa"
                    Timer {
                        interval: 20000; running: arcade.visible; repeat: true
                        onTriggered: { arcade.tick = 0; arcade.nextScene() }
                    }
                    Timer {
                        interval: 110; running: arcade.visible; repeat: true
                        onTriggered: {
                            arcade.tick++
                            if (arcade.scene === "pacman" && !arcade.beat) arcade.run++
                        }
                    }
                    Text {
                        text: arcade.scene === "pong" ? "[ tty tennis ]   vim vs. emacs"
                            : Scenes.titles[arcade.scene] || "$ pacman " + arcade.transaction[0]
                        color: root.palette.text || "#cdd6f4"; font.family: "monospace"; font.pixelSize: arcade.typeSize
                    }
                    Text {
                        visible: arcade.scene === "pacman"
                        text: "[" + " ".repeat(arcade.eaten) + (arcade.beat % 2 ? "C" : "c")
                              + "· ".repeat(16).slice(arcade.eaten) + "]"
                        color: arcade.ink; font.family: "monospace"; font.pixelSize: arcade.typeSize
                    }
                    Text {
                        visible: arcade.scene === "pacman"
                        text: arcade.beat < 33 ? "resolving dependencies..." : arcade.transaction[1]
                        opacity: arcade.beat < 33 ? 0.6 : 1
                        color: arcade.ink; font.family: "monospace"; font.pixelSize: arcade.typeSize
                    }
                    Text {
                        visible: arcade.scene !== "pacman"
                        text: visible ? arcade.gameFrame() : ""
                        textFormat: Text.PlainText
                        color: arcade.ink; font.family: "monospace"; font.pixelSize: arcade.typeSize
                    }
                }
                MouseArea {
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.BlankCursor
                    onPressed: Qt.quit()
                    onWheel: Qt.quit()
                    onPositionChanged: if (Date.now() - sky.started > 350) Qt.quit()
                }
            }
        }
    }
}
