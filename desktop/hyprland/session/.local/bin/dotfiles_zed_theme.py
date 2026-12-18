import json
import os
from pathlib import Path

from dotfiles_app_themes import ANSI


def write_zed_theme(directory, theme, colors, atomic_write):
    config = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')).absolute()
    zed = config / 'zed'
    if not zed.is_dir():
        return

    palette = ('gruvbox-light' if theme.startswith('gruvbox-light') else
               'gruvbox' if theme.startswith('gruvbox') else theme)
    style = {
        'background': colors['bg'], 'surface.background': colors['bg'],
        'elevated_surface.background': colors['edge'], 'border': colors['edge'],
        'text': colors['text'], 'text.muted': colors['muted'],
        'text.accent': colors['accent'], 'icon': colors['text'],
        'editor.background': colors['bg'], 'editor.foreground': colors['text'],
        'editor.gutter.background': colors['bg'], 'editor.active_line.background': colors['edge'],
        'editor.line_number': colors['muted'], 'editor.active_line_number': colors['accent'],
        'players': [{'cursor': colors['accent'], 'background': colors['accent'],
                     'selection': colors['edge']}],
        'terminal.background': colors['bg'], 'terminal.foreground': colors['text'],
    }
    for prefix, values in zip(('', 'bright_'), ANSI[palette]):
        for name, value in zip(('black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white'), values.split()):
            style[f'terminal.ansi.{prefix}{name}'] = value
    data = {'name': 'Dotfiles', 'author': 'Dotfiles', 'themes': [{
        'name': 'Dotfiles', 'appearance': 'light' if palette in ('latte', 'gruvbox-light') else 'dark',
        'style': style,
    }]}
    atomic_write(directory / 'zed.json', json.dumps(data, indent=2) + '\n')
    themes = zed / 'themes'
    themes.mkdir(exist_ok=True)
    link = themes / 'dotfiles.json'
    if not link.exists() and not link.is_symlink():
        link.symlink_to(directory.parent / 'current/zed.json')
