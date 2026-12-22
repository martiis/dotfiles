hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })

hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")

local state_home = os.getenv("XDG_STATE_HOME")
if not state_home or state_home == "" then
    state_home = os.getenv("HOME") .. "/.local/state"
end
local borders = { "cba6f7ee", "89b4faee", "595959aa" }
local border_file = io.open(state_home .. "/dotfiles-theme/current/borders", "r")
if border_file then
    local content = border_file:read("*a")
    border_file:close()
    local first, second, third = content:match("^(%x+)\n(%x+)\n(%x+)\n?$")
    if first and #first == 8 and #second == 8 and #third == 8 then
        borders = { first, second, third }
    end
end

hl.config({
    general = {
        gaps_in = 3,
        gaps_out = 5,
        border_size = 2,
        col = {
            active_border = { colors = { "rgba(" .. borders[1] .. ")", "rgba(" .. borders[2] .. ")" }, angle = 45 },
            inactive_border = "rgba(" .. borders[3] .. ")",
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

hl.layer_rule({ name = "workspace-map-blur", match = { namespace = "^dotfiles-workspace-map$" }, blur = true })
hl.layer_rule({ name = "instant-quick-settings", match = { namespace = "^dotfiles-quick-settings$" }, no_anim = true })

hl.window_rule({ name = "suppress-maximize-events", match = { class = ".*" }, suppress_event = "maximize" })
hl.window_rule({
    name = "fix-xwayland-drags",
    match = { class = "^$", title = "^$", xwayland = true, float = true, fullscreen = false, pin = false },
    no_focus = true,
})
hl.window_rule({ name = "focus-firefox-on-activate", match = { class = "^firefox$" }, focus_on_activate = true })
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
    hl.exec_cmd([["$HOME/.local/bin/dotfiles-theme" startup]])
    hl.exec_cmd([["$HOME/.local/bin/dotfiles-theme" waybar]])
    hl.exec_cmd([["$HOME/.local/bin/dotfiles-notification-panel" swaync]])
    hl.exec_cmd([[command -v swayosd-server >/dev/null && exec "$HOME/.local/bin/dotfiles-notification-panel" swayosd-server]])
    hl.exec_cmd([["$HOME/.local/bin/dotfiles-osd" watch-layout]])
    hl.exec_cmd([[command -v tailscale >/dev/null && exec "$HOME/.local/bin/dotfiles-theme" tailscale]])
    hl.exec_cmd([[command -v netbird-ui >/dev/null && exec netbird-ui]])
    hl.exec_cmd("hypridle")
    hl.exec_cmd([["$HOME/.local/bin/dotfiles-theme" hyprpaper]])
    hl.exec_cmd("hyprsunset")
    hl.exec_cmd("systemctl --user start hyprpolkitagent")
    hl.exec_cmd("wl-paste --type text --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")
end)

hl.bind("SUPER + RETURN", hl.dsp.exec_cmd('"$HOME/.local/bin/dotfiles-alacritty"'), { description = "Open terminal" })
hl.bind("SUPER + SHIFT + RETURN", hl.dsp.exec_cmd("herdr-app"), { description = "Open Herdr" })
hl.bind("SUPER + W", hl.dsp.window.close(), { description = "Close window" })
hl.bind("SUPER + M", hl.dsp.exec_cmd('"$HOME/.local/bin/dotfiles-hypr-power"'), { description = "Power menu" })
hl.bind("SUPER + E", hl.dsp.exec_cmd('xdg-open "$HOME"'), { description = "Open file manager" })
hl.bind("SUPER + SPACE", hl.dsp.exec_cmd([["$HOME/.local/bin/dotfiles-theme" wofi --show drun]]), { description = "Open applications" })
hl.bind("SUPER + SHIFT + SPACE", hl.dsp.exec_cmd('"$HOME/.local/bin/dotfiles-quick-settings" --menu'), { description = "Quick settings" })
hl.bind("SUPER + slash", hl.dsp.exec_cmd('"$HOME/.local/bin/dotfiles-shortcuts"'), { description = "Open shortcut guide" })
hl.bind("SUPER + grave", hl.dsp.exec_cmd("qs ipc -c workspace-map call overview dismiss 2>/dev/null || qs -c workspace-map --no-duplicate"), { description = "Toggle workspace map" })
hl.bind("SUPER + N", hl.dsp.exec_cmd("swaync-client --toggle-panel"), { description = "Toggle notification center" })
hl.bind("SUPER + B", hl.dsp.exec_cmd("firefox --new-window about:blank"), { description = "Open a new Firefox window" })
hl.bind("SUPER + SHIFT + V", hl.dsp.exec_cmd([[selection=$(cliphist list | "$HOME/.local/bin/dotfiles-theme" wofi --dmenu --prompt "Clipboard") &&
    [ -n "$selection" ] && file=$(mktemp) && trap 'rm -f -- "$file"' EXIT &&
    printf '%s\n' "$selection" | cliphist decode > "$file" && wl-copy < "$file"]]), { description = "Clipboard history" })
hl.bind("SUPER + F", hl.dsp.window.fullscreen({ mode = "maximized" }), { description = "Maximize window" })
hl.bind("SUPER + SHIFT + F", hl.dsp.window.fullscreen({ mode = "fullscreen" }), { description = "Fullscreen window" })
hl.bind("SUPER + P", hl.dsp.window.pseudo(), { description = "Toggle pseudo tiling" })
hl.bind("SUPER + J", hl.dsp.layout("togglesplit"), { description = "Toggle split" })
local function screenshot(geometry_cmd)
    return hl.dsp.exec_cmd('geometry=$(' .. geometry_cmd .. ') && [ -n "$geometry" ] && ' ..
        'directory="$(xdg-user-dir PICTURES)/Hyprshot" && mkdir -p -- "$directory" && ' ..
        'file="$directory/$(date +%Y%m%d_%H%M%S).png" && ' ..
        'grim -g "$geometry" - | tee -- "$file" | wl-copy --type image/png')
end

hl.bind("PRINT", screenshot("slurp"), { description = "Screenshot region" })
hl.bind("SHIFT + PRINT", screenshot([=[hyprctl activewindow -j | jq -er 'select(.at and .size) | "\(.at[0]),\(.at[1]) \(.size[0])x\(.size[1])"']=]), { description = "Screenshot window" })
hl.bind("SUPER + L", hl.dsp.exec_cmd('"$HOME/.local/bin/dotfiles-lock"'), { description = "Lock screen" })
hl.bind("SUPER + SHIFT + L", hl.dsp.exec_cmd("systemctl suspend"), { description = "Suspend" })

for _, item in ipairs({
    { "left", -15, 0 }, { "right", 15, 0 },
    { "up", 0, -15 }, { "down", 0, 15 },
}) do
    local direction, x, y = item[1], item[2], item[3]
    hl.bind("SUPER + " .. direction, hl.dsp.focus({ direction = direction }), { description = "Focus " .. direction })
    hl.bind("SUPER + CTRL + " .. direction, hl.dsp.window.swap({ direction = direction }), { description = "Swap window " .. direction })
    hl.bind("SUPER + SHIFT + " .. direction, hl.dsp.window.resize({ x = x, y = y, relative = true }), { repeating = true, description = "Resize window " .. direction })
end

for i = 1, 10 do
    local key = i % 10
    hl.bind("SUPER + " .. key, hl.dsp.focus({ workspace = i }), { description = "Focus workspace " .. i })
    hl.bind("SUPER + SHIFT + " .. key, hl.dsp.window.move({ workspace = i }), { description = "Move window to workspace " .. i })
end

hl.bind("SUPER + S", hl.dsp.workspace.toggle_special("magic"), { description = "Toggle special workspace" })
hl.bind("SUPER + SHIFT + S", hl.dsp.window.move({ workspace = "special:magic" }), { description = "Move window to special workspace" })
hl.bind("SUPER + mouse_down", hl.dsp.focus({ workspace = "e+1" }), { description = "Next workspace" })
hl.bind("SUPER + mouse_up", hl.dsp.focus({ workspace = "e-1" }), { description = "Previous workspace" })
hl.bind("SUPER + mouse:272", hl.dsp.window.drag(), { mouse = true, description = "Drag window" })
hl.bind("SUPER + mouse:273", hl.dsp.window.resize(), { mouse = true, description = "Resize window" })

local function with_osd(command, kind)
    return hl.dsp.exec_cmd(command .. [[ && "$HOME/.local/bin/dotfiles-osd" ]] .. kind)
end

hl.bind("XF86AudioRaiseVolume", with_osd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+", "volume"), { locked = true, repeating = true, description = "Raise volume" })
hl.bind("XF86AudioLowerVolume", with_osd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-", "volume"), { locked = true, repeating = true, description = "Lower volume" })
hl.bind("XF86AudioMute", with_osd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle", "volume"), { locked = true, description = "Mute audio" })
hl.bind("XF86AudioMicMute", with_osd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle", "microphone"), { locked = true, description = "Mute microphone" })
hl.bind("XF86MonBrightnessUp", with_osd("brightnessctl -e4 -n2 set 5%+", "brightness"), { locked = true, repeating = true, description = "Raise brightness" })
hl.bind("XF86MonBrightnessDown", with_osd("brightnessctl -e4 -n2 set 5%-", "brightness"), { locked = true, repeating = true, description = "Lower brightness" })
hl.bind("XF86AudioNext", hl.dsp.exec_cmd("playerctl next"), { locked = true, description = "Next track" })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true, description = "Play or pause" })
hl.bind("XF86AudioPlay", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true, description = "Play or pause" })
hl.bind("XF86AudioPrev", hl.dsp.exec_cmd("playerctl previous"), { locked = true, description = "Previous track" })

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
