import os
import subprocess
import tempfile
import unittest
from unittest import mock

from beluvu import paths, shortcut


class ShortcutTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        paths.init(self.tmp)
        self.exe = os.path.join(tempfile.mkdtemp(), 'Папка с пробелом', 'BeluvuLauncher.exe')
        os.makedirs(os.path.dirname(self.exe))
        open(self.exe, 'w').close()

    def test_path_goes_through_env_not_script(self):
        env = shortcut.build_env(self.exe)
        self.assertEqual(env['BLV_TARGET'], self.exe)
        self.assertEqual(env['BLV_DIR'], os.path.dirname(self.exe))
        self.assertNotIn(self.exe, ' '.join(shortcut.build_command()))

    def test_create_calls_powershell_with_env(self):
        run = mock.Mock(return_value=subprocess.CompletedProcess([], 0, stdout='C:\\Desk\\Beluvu Launcher.lnk\n', stderr=''))
        out = shortcut.create(self.exe, run=run)
        self.assertEqual(out, 'C:\\Desk\\Beluvu Launcher.lnk')
        args, kwargs = run.call_args
        self.assertEqual(kwargs['env']['BLV_TARGET'], self.exe)
        self.assertIn('-NoProfile', args[0])

    def test_create_raises_on_failure(self):
        run = mock.Mock(return_value=subprocess.CompletedProcess([], 1, stdout='', stderr='boom'))
        with self.assertRaises(RuntimeError):
            shortcut.create(self.exe, run=run)

    def test_missing_target_rejected(self):
        with self.assertRaises(RuntimeError):
            shortcut.create(os.path.join(self.tmp, 'nope.exe'), run=mock.Mock())

    def test_ensure_once_skips_from_sources(self):
        run = mock.Mock()
        with mock.patch.object(shortcut.sys, 'frozen', False, create=True):
            self.assertFalse(shortcut.ensure_once(run=run))
        run.assert_not_called()

    def test_skips_when_installer_made_shortcuts(self):
        run = mock.Mock()
        open(os.path.join(os.path.dirname(self.exe), 'unins000.exe'), 'w').close()
        with mock.patch.object(shortcut.sys, 'frozen', True, create=True), \
             mock.patch.object(shortcut.sys, 'executable', self.exe):
            self.assertFalse(shortcut.ensure_once(run=run))
        run.assert_not_called()

    def test_ensure_once_creates_then_marks(self):
        run = mock.Mock(return_value=subprocess.CompletedProcess([], 0, stdout='x', stderr=''))
        with mock.patch.object(shortcut.sys, 'frozen', True, create=True), \
             mock.patch.object(shortcut.sys, 'executable', self.exe):
            self.assertTrue(shortcut.ensure_once(run=run))
            self.assertTrue(shortcut.already_done())
            self.assertFalse(shortcut.ensure_once(run=run))
        self.assertEqual(run.call_count, 1)

    def test_failure_does_not_mark_done(self):
        run = mock.Mock(return_value=subprocess.CompletedProcess([], 1, stdout='', stderr='no'))
        with mock.patch.object(shortcut.sys, 'frozen', True, create=True), \
             mock.patch.object(shortcut.sys, 'executable', self.exe):
            self.assertFalse(shortcut.ensure_once(run=run))
        self.assertFalse(shortcut.already_done())


if __name__ == '__main__':
    unittest.main()
