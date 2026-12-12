"""Батник обновления не должен использовать timeout (он без консоли сразу выходит) и не открывает окно."""
import unittest
from unittest import mock

from beluvu import update


class UpdateScriptTests(unittest.TestCase):
    def script(self):
        return update.swap_script('C:\\tmp\\new', 'C:\\app.new', 'C:\\app', 1234)

    def test_no_timeout_command(self):
        self.assertNotIn('timeout /t', self.script())

    def test_uses_ping_for_delays(self):
        self.assertIn('ping -n 2 127.0.0.1', self.script())

    def test_spawn_has_no_window_and_no_detached(self):
        with mock.patch.object(update.sys, 'platform', 'win32'), \
                mock.patch.object(update.subprocess, 'Popen') as popen:
            update.spawn_hidden(['cmd', '/c', 'x.bat'])
        kwargs = popen.call_args.kwargs
        self.assertEqual(kwargs['creationflags'], 0x08000000)
        self.assertEqual(kwargs['stdin'], update.subprocess.DEVNULL)


if __name__ == '__main__':
    unittest.main()
