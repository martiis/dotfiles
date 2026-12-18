import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / 'home'
        self.home.mkdir()
        self.repo = self.base / 'repo'
        (self.repo / 'scripts').mkdir(parents=True)
        for path in ('setup.sh', 'scripts/common.sh', 'scripts/migrate-links.py'):
            shutil.copyfile(ROOT / path, self.repo / path)

    def source(self, package, name):
        path = self.repo / 'stow' / package / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('config')
        return path

    def old_link(self, package, name):
        link = self.home / name
        link.parent.mkdir(parents=True, exist_ok=True)
        target = self.repo / 'v3' / package / name
        link.symlink_to(os.path.relpath(target, link.parent))
        return link

    def run_migration(self, *args):
        return subprocess.run(['bash', str(self.repo / 'setup.sh'), 'migrate-links', *args],
                              env={**os.environ, 'HOME': str(self.home)},
                              capture_output=True, text=True, check=True, timeout=10)

    def test_preview_and_apply_and_idempotence(self):
        source = self.source('zsh', '.config/zsh/v3.zsh')
        link = self.old_link('zsh', '.config/zsh/v3.zsh')
        old = os.readlink(link)
        self.run_migration()
        self.assertEqual(os.readlink(link), old)
        self.run_migration('--apply')
        self.assertEqual(os.readlink(link), os.path.relpath(source, link.parent))
        self.assertEqual(link.read_text(), 'config')
        repeat = self.run_migration('--apply')
        self.assertIn('No v3 file links to migrate.', repeat.stdout)
        self.assertEqual(os.readlink(link), os.path.relpath(source, link.parent))

    def test_accepts_absolute_links_into_the_same_checkout(self):
        source = self.source('tmux', '.tmux.conf')
        link = self.home / '.tmux.conf'
        link.symlink_to(self.repo / 'v3/tmux/.tmux.conf')
        self.run_migration('--apply')
        self.assertEqual(link.resolve(), source)

    def test_foreign_stale_and_regular_files_are_preserved(self):
        self.source('zsh', '.config/zsh/v3.zsh')
        self.source('tmux', '.tmux.conf')
        self.source('yazi', '.config/yazi/yazi.toml')
        foreign = self.home / '.config/zsh/v3.zsh'
        foreign.parent.mkdir(parents=True)
        foreign.symlink_to('/elsewhere/v3.zsh')
        regular = self.home / '.tmux.conf'
        regular.write_text('local')
        stale = self.old_link('yazi', '.config/yazi/yazi.toml')
        stale.unlink()
        stale.symlink_to('missing')
        self.run_migration('--apply')
        self.assertEqual(os.readlink(foreign), '/elsewhere/v3.zsh')
        self.assertEqual(regular.read_text(), 'local')
        self.assertEqual(os.readlink(stale), 'missing')

    def test_indirect_target_is_not_treated_as_an_old_link(self):
        self.source('tmux', '.tmux.conf')
        expected = self.repo / 'v3/tmux/.tmux.conf'
        outside = self.base / 'outside'
        (outside / 'child').mkdir(parents=True)
        (outside / 'v3/tmux').mkdir(parents=True)
        foreign = outside / 'v3/tmux/.tmux.conf'
        foreign.write_text('foreign')
        alias = self.repo / 'alias'
        alias.symlink_to(outside / 'child', target_is_directory=True)
        target = alias / '..' / expected.relative_to(self.repo)
        link = self.home / '.tmux.conf'
        link.symlink_to(target)
        self.assertEqual(link.read_text(), 'foreign')
        self.run_migration('--apply')
        self.assertEqual(os.readlink(link), str(target))

    def test_symlink_parent_is_preserved(self):
        self.source('zsh', '.config/zsh/v3.zsh')
        outside = self.base / 'outside'
        (outside / 'zsh').mkdir(parents=True)
        link = outside / 'zsh/v3.zsh'
        old = os.path.relpath(self.repo / 'v3/zsh/.config/zsh/v3.zsh', self.home / '.config/zsh')
        link.symlink_to(old)
        (self.home / '.config').symlink_to(outside, target_is_directory=True)
        self.run_migration('--apply')
        self.assertEqual(os.readlink(link), old)

    def test_gnome_waits_for_moved_source(self):
        self.source('alacritty', '.config/gnome-xdg-terminals.list')
        link = self.old_link('alacritty', '.config/gnome-xdg-terminals.list')
        old = os.readlink(link)
        self.run_migration('--apply')
        self.assertEqual(os.readlink(link), old)
        destination = self.repo / 'desktop/gnome/terminal/.config/gnome-xdg-terminals.list'
        destination.parent.mkdir(parents=True)
        destination.write_text('terminal')
        self.run_migration('--apply')
        self.assertEqual(os.readlink(link), os.path.relpath(destination, link.parent))
        self.assertEqual(link.read_text(), 'terminal')
