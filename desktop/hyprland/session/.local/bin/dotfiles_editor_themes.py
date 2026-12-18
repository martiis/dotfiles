import json
import os
from pathlib import Path
import re

from dotfiles_app_themes import ANSI


def set_table_values(content, table, values):
    header = re.compile(r'^\[' + re.escape(table) + r'\]\s*$', re.MULTILINE)
    match = header.search(content)
    if match is None:
        content += f'\n[{table}]\n'
        match = header.search(content)
    next_header = re.search(r'^\[', content[match.end():], re.MULTILINE)
    end = match.end() + next_header.start() if next_header else len(content)
    body = content[match.end():end]
    for key, value in values.items():
        assignment = re.compile(r'^\s*' + re.escape(key) + r'\s*=.*$', re.MULTILINE)
        body = assignment.sub('', body)
        body += f'\n{key} = "{value}"' if isinstance(value, str) else f'\n{key} = {str(value).lower()}'
    return content[:match.end()] + body + '\n' + content[end:]


def write_editor_themes(directory, theme, colors, atomic_write):
    config = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config'))
    source = config / 'herdr/config.toml'
    if source.is_file():
        write_herdr_tui(source, directory, colors, atomic_write)
    write_herdr_app(directory, theme, colors, atomic_write)


def write_herdr_tui(source, directory, colors, atomic_write):
    content = set_table_values(source.read_text(), 'theme', {'auto_switch': False})
    content = set_table_values(content, 'theme.custom', {
        'sidebar_bg': colors['bg'], 'active_row_bg': colors['edge'],
        'selection_bg': colors['edge'], 'panel_bg': 'reset',
        'accent': colors['accent'], 'red': colors['alert'], 'text': colors['text'],
    })
    atomic_write(directory / 'herdr.toml', content)


def write_herdr_app(directory, theme, colors, atomic_write):
    home = Path(os.environ.get('HERDR_APP_HOME', Path.home() / '.config/herdr-app'))
    settings = home / 'settings.json'
    if not settings.is_file():
        return
    palette = ('gruvbox-light' if theme.startswith('gruvbox-light') else
               'gruvbox' if theme.startswith('gruvbox') else theme)
    theme = {
        'background': colors['bg'], 'foreground': colors['text'],
        'selection': colors['edge'], 'cursor': colors['text'],
        'ansi': ' '.join(ANSI[palette]).split(),
    }
    atomic_write(directory / 'herdr-app.json', json.dumps(theme, indent=2) + '\n')
    themes = home / 'themes'
    if themes.is_symlink():
        return
    themes.mkdir(exist_ok=True)
    link = themes / 'dotfiles.json'
    if not link.exists() and not link.is_symlink():
        link.symlink_to(directory.parent / 'current/herdr-app.json')
