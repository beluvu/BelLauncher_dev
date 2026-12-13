import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from beluvu import loaders, magma, paths


class MagmaTest(unittest.TestCase):
    def test_release_matrix_and_repair(self):
        with tempfile.TemporaryDirectory() as root, patch.object(paths, 'root', return_value=root):
            self.assertEqual(len(magma.MATRIX), 22)
            for mc, meta in magma.MATRIX.items():
                with self.subTest(mc=mc):
                    vid = loaders.ensure('magma', mc)
                    profile = json.loads((Path(root)/'versions'/vid/(vid+'.json')).read_text())
                    self.assertEqual(profile['inheritsFrom'], mc)
                    self.assertEqual(profile['mainClass'], 'io.github.magma.launch.MagmaClient')
                    title = magma.ROOT / 'magma-title.jar'
                    self.assertTrue(title.is_file())
                    self.assertIn('-Dfabric.addMods=' + str(title.resolve()), profile['arguments']['jvm'])
                    libraries = [lib['name'] for lib in profile['libraries']]
                    self.assertIn('io.github.magma:magma-core:' + magma.VERSION, libraries)
                    self.assertFalse(any('fabric-loader:' in lib for lib in libraries))
                    self.assertEqual(any(':intermediary:' in lib for lib in libraries), not mc.startswith('26.'))
                    self.assertIn(meta['java'], (17, 21, 25))
            jar, = Path(root).rglob('*.jar')
            jar.write_bytes(b'broken')
            loaders.ensure('magma', '26.3')
            self.assertEqual(magma.file_hash(jar, 'sha256'), magma.SHA256)
            with ZipFile(jar) as z:
                self.assertIn('io/github/magma/launch/MagmaClient.class', z.namelist())

    def test_reject_unsupported(self):
        for version in ('1.20.1', '26.4', '26.3-pre1', '../'):
            with self.assertRaises(ValueError):
                loaders.ensure('magma', version)

