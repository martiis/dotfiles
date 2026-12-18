hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })

hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")

hl.config({
    general = {
        gaps_in = 3,
        gaps_out = 5,
        border_size = 2,
        col = {
            active_border = { colors = { "rgba(cba6f7ee)", "rgba(89b4faee)" }, angle = 45 },
            inactive_border = "rgba(595959aa)",
        },
        layout = "dwindle",
    },
    decoration = {
        rounding = 10,
        shadow = { enabled = true, range = 4, render_power = 3, color = 0xee1a1a1a },
        blur = { enabled = true, size = 3, passes = 1 },
    },
    dwindle = { preserve_split = true },
    misc = {
        disable_hyprland_logo = true,
        disable_splash_rendering = true,
        force_default_wallpaper = 0,
    },
    input = {
        kb_layout = "us,lt",
        kb_options = "grp:alt_shift_toggle",
        follow_mouse = 2,
        touchpad = { natural_scroll = true },
    },
})

hl.animation({ leaf = "windows", enabled = true, speed = 2.2, bezier = "default" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 1.4, bezier = "default" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 1.8, bezier = "default" })
hl.animation({ leaf = "specialWorkspace", enabled = true, speed = 1.8, bezier = "default" })
hl.animation({ leaf = "layers", enabled = true, speed = 2, bezier = "default" })
hl.animation({ leaf = "fade", enabled = true, speed = 1.6, bezier = "default" })

hl.layer_rule({ name = "instant-quick-settings", match = { namespace = "^dotfiles-quick-settings$" }, no_anim = true })

hl.window_rule({ name = "suppress-maximize-events", match = { class = ".*" }, suppress_event = "maximize" })
hl.window_rule({
    name = "fix-xwayland-drags",
    match = { class = "^$", title = "^$", xwayland = true, float = true, fullscreen = false, pin = false },
    no_focus = true,
})
hl.window_rule({ name = "float-pavucontrol", match = { class = "^org.pulseaudio.pavucontrol$" }, float = true })
hl.window_rule({
    name = "float-wifi-picker",
    match = { class = "^dotfiles-wifi$" },
    float = true,
    size = "576 380",
    center = true,
})
hl.window_rule({
    name = "float-bluetooth-picker",
    match = { class = "^dotfiles-bluetooth$" },
    float = true,
    size = "576 380",
    center = true,
})
hl.window_rule({ name = "float-polkit-agent", match = { class = "^org.hyprland.polkit-agent$" }, float = true })

hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })

hl.on("hyprland.start", function()
    hl.exec_cmd("waybar")
    hl.exec_cmd("swaync")
    hl.exec_cmd("command -v swayosd-server >/dev/null && exec swayosd-server")
    hl.exec_cmd([["$HOME/.local/bin/dotfiles-osd" watch-layout]])
    hl.exec_cmd("command -v tailscale >/dev/null && exec tailscale systray --theme dark:nobg")
    hl.exec_cmd("hypridle")
    hl.exec_cmd("hyprpaper")
    hl.exec_cmd("hyprsunset")
    hl.exec_cmd("systemctl --user start hyprpolkitagent")
    hl.exec_cmd("wl-paste --type text --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")
end)

hl.bind("SUPER + RETURN", hl.dsp.exec_cmd("alacritty"))
hl.bind("SUPER + SHIFT + RETURN", hl.dsp.exec_cmd("herdr-app"))
hl.bind("SUPER + W", hl.dsp.window.close())
hl.bind("SUPER + M", hl.dsp.exec_cmd('"$HOME/.local/bin/dotfiles-hypr-power"'))
hl.bind("SUPER + E", hl.dsp.exec_cmd("nautilus"))
hl.bind("SUPER + SPACE", hl.dsp.exec_cmd("wofi --show drun"))
hl.bind("SUPER + SHIFT + SPACE", hl.dsp.exec_cmd('"$HOME/.local/bin/dotfiles-quick-settings" --menu'))
hl.bind("SUPER + B", hl.dsp.exec_cmd("xdg-open https://www.google.com"))
hl.bind("SUPER + SHIFT + V", hl.dsp.exec_cmd([[selection=$(cliphist list | wofi --dmenu --prompt "Clipboard") &&
    [ -n "$selection" ] && file=$(mktemp) && trap 'rm -f -- "$file"' EXIT &&
    printf '%s\n' "$selection" | cliphist decode > "$file" && wl-copy < "$file"]]))
hl.bind("SUPER + F", hl.dsp.window.fullscreen({ mode = "maximized" }))
hl.bind("SUPER + SHIFT + F", hl.dsp.window.fullscreen({ mode = "fullscreen" }))
hl.bind("SUPER + P", hl.dsp.window.pseudo())
hl.bind("SUPER + J", hl.dsp.layout("togglesplit"))
local function screenshot(geometry_cmd)
    return hl.dsp.exec_cmd('geometry=$(' .. geometry_cmd .. ') && [ -n "$geometry" ] && ' ..
        'directory="$(xdg-user-dir PICTURES)/Hyprshot" && mkdir -p -- "$directory" && ' ..
        'file="$directory/$(date +%Y%m%d_%H%M%S).png" && ' ..
        'grim -g "$geometry" - | tee -- "$file" | wl-copy --type image/png')
end

hl.bind("PRINT", screenshot("slurp"))
hl.bind("SHIFT + PRINT", screenshot([=[hyprctl activewindow -j | jq -er 'select(.at and .size) | "\(.at[0]),\(.at[1]) \(.size[0])x\(.size[1])"']=]))
hl.bind("SUPER + L", hl.dsp.exec_cmd("hyprlock"))
hl.bind("SUPER + SHIFT + L", hl.dsp.exec_cmd("systemctl suspend"))

for _, item in ipairs({
    { "left", -15, 0 }, { "right", 15, 0 },
    { "up", 0, -15 }, { "down", 0, 15 },
}) do
    local direction, x, y = item[1], item[2], item[3]
    hl.bind("SUPER + " .. direction, hl.dsp.focus({ direction = direction }))
    hl.bind("SUPER + CTRL + " .. direction, hl.dsp.window.swap({ direction = direction }))
    hl.bind("SUPER + SHIFT + " .. direction, hl.dsp.window.resize({ x = x, y = y, relative = true }), { repeating = true })
end

for i = 1, 10 do
    local key = i % 10
    hl.bind("SUPER + " .. key, hl.dsp.focus({ workspace = i }))
    hl.bind("SUPER + SHIFT + " .. key, hl.dsp.window.move({ workspace = i }))
end

hl.bind("SUPER + S", hl.dsp.workspace.toggle_special("magic"))
hl.bind("SUPER + SHIFT + S", hl.dsp.window.move({ workspace = "special:magic" }))
hl.bind("SUPER + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind("SUPER + mouse_up", hl.dsp.focus({ workspace = "e-1" }))
hl.bind("SUPER + mouse:272", hl.dsp.window.drag(), { mouse = true })
hl.bind("SUPER + mouse:273", hl.dsp.window.resize(), { mouse = true })

local function with_osd(command, kind)
    return hl.dsp.exec_cmd(command .. [[ && "$HOME/.local/bin/dotfiles-osd" ]] .. kind)
end

hl.bind("XF86AudioRaiseVolume", with_osd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+", "volume"), { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume", with_osd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-", "volume"), { locked = true, repeating = true })
hl.bind("XF86AudioMute", with_osd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle", "volume"), { locked = true })
hl.bind("XF86AudioMicMute", with_osd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle", "microphone"), { locked = true })
hl.bind("XF86MonBrightnessUp", with_osd("brightnessctl -e4 -n2 set 5%+", "brightness"), { locked = true, repeating = true })
hl.bind("XF86MonBrightnessDown", with_osd("brightnessctl -e4 -n2 set 5%-", "brightness"), { locked = true, repeating = true })
hl.bind("XF86AudioNext", hl.dsp.exec_cmd("playerctl next"), { locked = true })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPlay", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPrev", hl.dsp.exec_cmd("playerctl previous"), { locked = true })

local config_home = os.getenv("XDG_CONFIG_HOME")
if not config_home or config_home == "" then
    config_home = os.getenv("HOME") .. "/.config"
end
local local_path = config_home .. "/hypr/local.lua"
local local_file, local_error, local_code = io.open(local_path, "r")
if local_file then
    local_file:close()
    assert(loadfile(local_path))()
elseif local_code ~= 2 then
    error(local_error)
end
