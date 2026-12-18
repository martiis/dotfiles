import json
import os
from pathlib import Path


# https://github.com/catppuccin/alacritty/tree/3471f96779050275eacc173b540e2d47e7b8820f
# https://github.com/alacritty/alacritty-theme/tree/52d05307d64d988e16678f98f876b54592c2777f
# Gruvbox light uses dark black so ANSI black text remains legible on a light background.
ANSI = {
    'latte': (
        '#5c5f77 #d20f39 #40a02b #df8e1d #1e66f5 #ea76cb #179299 #acb0be',
        '#6c6f85 #de293e #49af3d #eea02d #456eff #fe85d8 #2d9fa8 #bcc0cc'),
    'frappe': (
        '#51576d #e78284 #a6d189 #e5c890 #8caaee #f4b8e4 #81c8be #a5adce',
        '#626880 #e67172 #8ec772 #d9ba73 #7b9ef0 #f2a4db #5abfb5 #b5bfe2'),
    'macchiato': (
        '#494d64 #ed8796 #a6da95 #eed49f #8aadf4 #f5bde6 #8bd5ca #a5adcb',
        '#5b6078 #ec7486 #8ccf7f #e1c682 #78a1f6 #f2a9dd #63cbc0 #b8c0e0'),
    'mocha': (
        '#45475a #f38ba8 #a6e3a1 #f9e2af #89b4fa #f5c2e7 #94e2d5 #a6adc8',
        '#585b70 #f37799 #89d88b #ebd391 #74a8fc #f2aede #6bd7ca #bac2de'),
    'gruvbox': (
        '#282828 #cc241d #98971a #d79921 #458588 #b16286 #689d6a #a89984',
        '#928374 #fb4934 #b8bb26 #fabd2f #83a598 #d3869b #8ec07c #ebdbb2'),
    'gruvbox-light': (
        '#282828 #cc241d #98971a #d79921 #458588 #b16286 #689d6a #7c6f64',
        '#928374 #9d0006 #79740e #b57614 #076678 #8f3f71 #427b58 #3c3836'),
}


def write_app_themes(directory, theme, colors, atomic_write):
    config = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')).absolute()
    base = json.dumps(str(config / 'alacritty/alacritty.toml'))
    bg, edge, text, muted, accent, brand = (
        colors[key] for key in ('bg', 'edge', 'text', 'muted', 'accent', 'brand'))
    content = f'''[general]
import = [{base}]

[colors.primary]
background = "{bg}"
foreground = "{text}"
bright_foreground = "{text}"
dim_foreground = "{muted}"

[colors.cursor]
text = "{bg}"
cursor = "{accent}"

[colors.vi_mode_cursor]
text = "{bg}"
cursor = "{brand}"

[colors.search.matches]
foreground = "{bg}"
background = "{muted}"

[colors.search.focused_match]
foreground = "{bg}"
background = "{accent}"

[colors.footer_bar]
foreground = "{text}"
background = "{edge}"

[colors.hints.start]
foreground = "{bg}"
background = "{accent}"

[colors.hints.end]
foreground = "{bg}"
background = "{muted}"

[colors.selection]
text = "{text}"
background = "{edge}"
'''
    palette = ('gruvbox-light' if theme.startswith('gruvbox-light') else
               'gruvbox' if theme.startswith('gruvbox') else theme)
    for group, values in zip(('normal', 'bright'), ANSI[palette]):
        content += f'\n[colors.{group}]\n'
        content += ''.join(f'{name} = "{value}"\n' for name, value in zip(
            ('black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white'), values.split()))
    atomic_write(directory / 'alacritty.toml', content)
    tmux_colors = {
        'bg': bg, 'fg': text, 'crust': bg, 'mantle': bg,
        'surface_0': edge, 'surface_1': edge, 'overlay_1': muted,
        'subtext_0': muted, 'mauve': accent, 'lavender': brand,
        'yellow': accent, 'overlay_0': edge, 'teal': brand,
        'blue': brand, 'maroon': brand,
        'red': colors['alert'], 'green': ANSI[palette][0].split()[2],
    }
    tmux = ''.join(f'set -g @thm_{name} "{value}"\n'
                   for name, value in tmux_colors.items())
    for name in ('session', 'application', 'cpu'):
        tmux += f'set -g @catppuccin_status_{name}_icon_fg "{bg}"\n'
    for name in ('session', 'application'):
        tmux += f'set -g @catppuccin_status_{name}_text_fg "{text}"\n'
    tmux += (f'set -g @catppuccin_status_application_icon_bg "{brand}"\n'
             f'set -g @catppuccin_status_cpu_icon_bg "{accent}"\n'
             'set -g @catppuccin_status_session_icon_bg "#{?client_prefix,#{@thm_red},#{@thm_green}}"\n'
             f'set -g @catppuccin_pane_active_border_style "fg={accent}"\n'
             f'set -g @catppuccin_pane_border_style "fg={edge}"\n'
             f'set -g status-style "fg={text},bg={bg}"\n'
             f'set -g pane-active-border-style "fg={accent}"\n'
             f'set -g pane-border-style "fg={edge}"\n')
    atomic_write(directory / 'tmux.conf', tmux)
