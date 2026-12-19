var titles = {
    freight: "[ mirror express ]   rolling release",
    aquarium: "[ fish shell ]   interactive mode",
    cuckoo: "[ crontab ]   hourly cuckoo",
    teapot: "[ HTTP 418 ]   brew server",
    dino: "[ offline dino ]   no route to host",
    popcorn: "[ kernel panic ]   lid not found",
    dvd: "[ /dev/dvd ]   corner hunt",
    forgetfs: "[ forgetfs ]   now where was I?"
}

function draw(scene, t, put) {
    switch (scene) {
    case "freight": {
        const x = t % 76 - 32
        put(0, x + 17, t % 4 < 2 ? "o  ." : ".  o")
        put(1, x + 22, "__   _")
        put(2, x, "[core]--[extra]--[multilib]_|=>")
        put(3, x, t % 2 ? " o  o    o   o    o     o   O-O" : " O  O    O   O    O     O   o-o")
        put(4, 0, "====================================")
        put(5, 0, "  |  ".repeat(8))
        break
    }
    case "aquarium": {
        const phase = t % 60
        const x = Math.min(phase, 60 - phase)
        put(0, 0, "~   ".repeat(10).slice(t % 4))
        for (let i = 0; i < 3; i++) put(4 - (t + i * 2) % 4, 4 + 12 * i, "o")
        put(1 + Math.round(1 + Math.sin(t / 4)), x, phase < 30 ? "><(((o>" : "<o)))><")
        put(5, 0, t % 8 < 4 ? "_/)_____.___/)______.._____/)____.__" : "_(\\_____.___(\\______.._____(\\____.__")
        break
    }
    case "cuckoo": {
        const p = t % 42
        const reach = p < 15 ? 0 : Math.min(8, p - 15, 42 - p)
        put(0, 8, "    /\\")
        put(1, 8, " __/  \\__")
        put(2, 8, "| 12:00  |")
        put(3, 8, "|________|" + "-".repeat(reach) + (reach ? "(o)>" : ""))
        put(2, 24, reach === 8 ? "CRON!" : "")
        put(4, 12, "|")
        put(5, 12 + Math.round(Math.sin(t / 3) * 2), "O")
        break
    }
    case "dino": {
        const step = Math.floor(t / 2)
        const obstacle = 35 - step % 40
        const lift = Math.min(2, Math.max(0, 9 - Math.abs(obstacle - 7)))
        put(2 - lift, 8, "(o)>")
        put(3 - lift, 4, "\\__/) ")
        put(4 - lift, 6, lift ? "' '" : step % 2 ? "/ |" : "| /")
        put(4, obstacle, "404")
        put(5, 0, "_.._____".repeat(6).slice(step % 8))
        break
    }
    case "teapot": {
        const p = t % 64
        const sway = Math.floor(t / 4) % 2
        put(0, 6 + sway, ")  (")
        put(1, 5 - sway, "(  )")
        put(2, 3, "  __o__")
        put(3, 2, "c(     )_/>")
        put(4, 4, "'---'")
        put(5, 0, p < 28 ? "BREW /coffee" : "418: I'm a teapot")
        if (p < 28) put(3, 28 - Math.floor(p / 2), "<[BREW]")
        else put(3, 14 + Math.floor((p - 28) / 2), "[418]>")
        break
    }
    case "popcorn": {
        put(4, 8, "\\                  /")
        put(5, 9, "'---- linux -----'")
        for (let i = 0; i < 6; i++) {
            const p = (t + 7 * i) % 19 / 18
            put(4 - Math.round(16 * p * (1 - p)), 9 + i * 3 + Math.round(2 * p), p < 0.3 ? "." : "*")
        }
        break
    }
    case "dvd": {
        const step = Math.floor(t / 2)
        const x = 26 - Math.abs(step % 52 - 26)
        const y = 3 - Math.abs(step % 6 - 3)
        put(y, x, ".--------.")
        put(y + 1, x, "|  DVD   |")
        put(y + 2, x, "'--------'")
        if ((x === 0 || x === 26) && (y === 0 || y === 3)) put(2, x ? 2 : 21, "CORNER!")
        break
    }
    case "forgetfs": {
        const files = ["notes.txt", "todo-final.txt", "where-is-my-file.md"]
        const p = t % 78
        const file = files[Math.floor(t / 78) % files.length]
        put(5, 0, p < 59 ? "$ ls ~/memory" : "$ ls     # I swear it was here")
        put(4, 2, "`--")
        for (let i = 0; i < file.length; i++) {
            const age = Math.max(0, p - 12 - (file.length - i) * 2)
            const lift = Math.floor(age / 3)
            if (lift <= 4) put(4 - lift, 6 + i + lift, file[i])
        }
        break
    }
    }
}
