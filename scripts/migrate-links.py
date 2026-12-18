import argparse
import os
from pathlib import Path
import tempfile

PACKAGES = ('alacritty', 'herdr-app', 'herdr-tui', 'tmux', 'yazi', 'zed', 'zsh')
GNOME = Path('.config/gnome-xdg-terminals.list')


def mappings_for(repo):
    for package in PACKAGES:
        root = repo / 'stow' / package
        for directory, dirs, files in os.walk(root):
            dirs[:] = [name for name in dirs if not (Path(directory) / name).is_symlink()]
            for name in files:
                source = Path(directory) / name
                relative = source.relative_to(root)
                if package == 'alacritty' and relative == GNOME:
                    continue
                if not source.is_symlink() and source.is_file():
                    yield package, relative, source
    gnome = repo / 'desktop/gnome/terminal' / GNOME
    if gnome.is_file() and not gnome.is_symlink():
        yield 'alacritty', GNOME, gnome


def has_linked_parent(link, home):
    parent = link.parent
    while parent != home:
        if parent.is_symlink():
            return True
        parent = parent.parent
    return False


def read_file_link(link, home):
    if has_linked_parent(link, home) or not link.is_symlink() or link.is_dir():
        return None
    try:
        return os.readlink(link)
    except FileNotFoundError:
        return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    repo = Path(__file__).resolve().parent.parent
    home = Path.home().resolve()

    plan = []
    for package, relative, source in mappings_for(repo):
        link = home / relative
        old = read_file_link(link, home)
        expected = repo / 'v3' / package / relative
        if old in (str(expected), os.path.relpath(expected, link.parent)):
            plan.append((link, old, os.path.relpath(source, link.parent)))

    if not plan:
        print('No v3 file links to migrate.')
    for link, old, new in plan:
        print(f'{link.relative_to(home)}: {old} -> {new}')
        if not args.apply:
            continue
        if read_file_link(link, home) != old:
            parser.exit(1, f'Link changed before migration: {link.relative_to(home)}\n')
        with tempfile.TemporaryDirectory(prefix='.migrate-links-', dir=link.parent) as temp:
            replacement = Path(temp) / 'link'
            replacement.symlink_to(new)
            if read_file_link(link, home) != old:
                parser.exit(1, f'Link changed before migration: {link.relative_to(home)}\n')
            os.replace(replacement, link)


if __name__ == '__main__':
    main()
