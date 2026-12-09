"""Профиль Magma Core для 1.20.2 строится из профиля Fabric (intermediary) и jar релиза. Без сети."""
import json
import os
import tempfile
import unittest
from unittest import mock

from beluvu import loaders

FAB_LOADERS = [{'loader': {'version': '0.20.1', 'stable': True}}]
FAB_PROFILE = {
    'id': 'fabric-loader-0.20.1-1.20.2', 'type': 'release', 'mainClass': 'net.fabricmc.loader.impl.launch.knot.KnotClient',
    'libraries': [
        {'name': 'net.fabricmc:fabric-loader:0.20.1', 'url': 'https://maven.fabricmc.net/'},
        {'name': 'net.fabricmc:intermediary:1.20.2', 'url': 'https://maven.fabricmc.net/'},
        {'name': 'org.ow2.asm:asm:9.10.1', 'url': 'https://maven.fabricmc.net/'},
    ],
}


def fake_fetch(url, *a, **k):
    if url.endswith('/profile/json'):
        return FAB_PROFILE
    if url.endswith('/1.20.2'):
        return FAB_LOADERS
    raise AssertionError('неожиданный адрес: ' + url)


class MagmaLoaderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = mock.patch.object(loaders, '_versions_dir', return_value=self.tmp.name)
        self.p.start()

    def tearDown(self):
        self.p.stop()
        self.tmp.cleanup()

    def test_profile_replaces_fabric_loader_with_magma_jar(self):
        with mock.patch.object(loaders, 'fetch_json', side_effect=fake_fetch):
            vid = loaders.ensure_magma('1.20.2')
        self.assertEqual(vid, 'magma-loader-0.20.1-1.20.2')
        with open(os.path.join(self.tmp.name, vid, vid + '.json'), encoding='utf-8') as f:
            prof = json.load(f)
        self.assertEqual(prof['inheritsFrom'], '1.20.2')
        self.assertEqual(prof['mainClass'], 'net.fabricmc.loader.impl.launch.knot.KnotClient')
        names = [lib['name'] for lib in prof['libraries']]
        self.assertIn('io.github.magma:magma-core:0.20.1', names)
        self.assertIn('net.fabricmc:intermediary:1.20.2', names)
        self.assertNotIn('net.fabricmc:fabric-loader:0.20.1', names)
        magma = prof['libraries'][0]['downloads']['artifact']
        self.assertTrue(magma['url'].startswith('https://github.com/beluvu/Magma-Core-By-Beluvu-Fabric-Loader-Fork-/releases/download/v0.20.1-magma.1/'))
        self.assertEqual(magma['size'], 2771897)
        self.assertEqual(len(magma['sha1']), 40)

    def test_unsupported_version_is_explained(self):
        with self.assertRaisesRegex(RuntimeError, 'только: 1.20.2'):
            loaders.ensure_magma('1.21.1')

    def test_offline_uses_existing_profile(self):
        with mock.patch.object(loaders, 'fetch_json', side_effect=fake_fetch):
            loaders.ensure_magma('1.20.2')
        with mock.patch.object(loaders, 'fetch_json', side_effect=OSError('нет сети')):
            self.assertEqual(loaders.ensure_magma('1.20.2'), 'magma-loader-0.20.1-1.20.2')

    def test_ensure_dispatches_magma(self):
        with mock.patch.object(loaders, 'ensure_magma', return_value='x') as m:
            self.assertEqual(loaders.ensure('magma', '1.20.2'), 'x')
            m.assert_called_once_with('1.20.2')


if __name__ == '__main__':
    unittest.main()
