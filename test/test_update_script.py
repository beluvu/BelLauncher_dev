import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from beluvu import update  # noqa: E402


class UpdateScriptTest(unittest.TestCase):
    def test_script_waits_then_kills_stuck_launcher(self):
        script = update.swap_script('C:\\L\\BeluvuLauncher.new\\BeluvuLauncher', 'C:\\L\\BeluvuLauncher.new',
                                    'C:\\L\\Beluvu Launcher', 4242)
        self.assertIn('if %waited% GEQ 30 goto kill', script)
        self.assertIn('taskkill /PID 4242 /F', script)

    def test_script_swaps_whole_folder_with_rollback(self):
        script = update.swap_script('C:\\new\\root', 'C:\\new', 'C:\\L\\Beluvu Launcher', 1)
        self.assertIn('move /Y "C:\\L\\Beluvu Launcher" "C:\\L\\Beluvu Launcher.old"', script)
        self.assertIn('move /Y "C:\\new\\root" "C:\\L\\Beluvu Launcher"', script)
        self.assertIn('move /Y "C:\\L\\Beluvu Launcher.old" "C:\\L\\Beluvu Launcher"', script)
        self.assertIn('start "" "C:\\L\\Beluvu Launcher\\BeluvuLauncher.exe"', script)


if __name__ == '__main__':
    unittest.main()
