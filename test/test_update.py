import os
import tempfile
import unittest
from unittest import mock

from beluvu import update


class VersionTests(unittest.TestCase):
    def test_newer(self):
        self.assertTrue(update.is_newer('1.0.1', '1.0.0'))
        self.assertTrue(update.is_newer('1.10.0', '1.9.9'))
        self.assertFalse(update.is_newer('1.0.0', '1.0.0'))
        self.assertFalse(update.is_newer('0.9.0', '1.0.0'))

    def test_bad_version(self):
        with self.assertRaises(update.UpdateError):
            update.parse('1.0')


class DownloadTests(unittest.TestCase):
    def test_refuses_non_https(self):
        with self.assertRaises(update.UpdateError):
            update.download('http://example.com/a.exe', 'ab' * 32, 10, os.path.join(tempfile.gettempdir(), 'x.exe'))

    def test_rejects_bad_checksum(self):
        class Resp:
            def __init__(self, data): self._d = data
            def read(self, n): d, self._d = self._d, b''; return d
            def __enter__(self): return self
            def __exit__(self, *a): return False
        data = b'hello world'
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, 'new.exe')
            with mock.patch('urllib.request.urlopen', return_value=Resp(data)):
                with self.assertRaises(update.UpdateError):
                    update.download('https://example.com/a.exe', '0' * 64, len(data), dest)
            self.assertFalse(os.path.exists(dest))
            self.assertFalse(os.path.exists(dest + '.part'))

    def test_accepts_matching_checksum(self):
        import hashlib
        class Resp:
            def __init__(self, data): self._d = data
            def read(self, n): d, self._d = self._d, b''; return d
            def __enter__(self): return self
            def __exit__(self, *a): return False
        data = b'exe-bytes'
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, 'new.exe')
            with mock.patch('urllib.request.urlopen', return_value=Resp(data)):
                update.download('https://example.com/a.exe', hashlib.sha256(data).hexdigest(), len(data), dest)
            with open(dest, 'rb') as f:
                self.assertEqual(f.read(), data)


class ApplyTests(unittest.TestCase):
    def test_refuses_when_not_frozen(self):
        with mock.patch('sys.frozen', False, create=True):
            with self.assertRaises(update.UpdateError):
                update.app_dir()

    def test_safe_extract_blocks_traversal(self):
        import io
        import zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            z.writestr('BeluvuLauncher/../../evil.txt', 'x')
        with tempfile.TemporaryDirectory() as tmp:
            zp = os.path.join(tmp, 'u.zip')
            with open(zp, 'wb') as f:
                f.write(buf.getvalue())
            with self.assertRaises(update.UpdateError):
                update.safe_extract(zp, os.path.join(tmp, 'out'))

    def test_find_root_accepts_nested_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, 'BeluvuLauncher'))
            open(os.path.join(tmp, 'BeluvuLauncher', 'BeluvuLauncher.exe'), 'w').close()
            self.assertEqual(update.find_root(tmp), os.path.join(tmp, 'BeluvuLauncher'))

    def test_swap_keeps_installer_uninstaller(self):
        s = update.swap_script('C:\\n\\root', 'C:\\n', 'C:\\L\\Beluvu Launcher', 1)
        self.assertIn('unins000.exe" "C:\\L\\Beluvu Launcher\\unins000.exe"', s)

    def test_find_root_rejects_missing_exe(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(update.UpdateError):
                update.find_root(tmp)


if __name__ == '__main__':
    unittest.main()
