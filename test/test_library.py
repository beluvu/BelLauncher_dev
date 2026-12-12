"""Границы профилей и обновление модпаков без сетевых запросов."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from beluvu import custom_installs, installs, instance, modrinth, paths, settings
from beluvu.api import Api


class LibraryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        paths.init(temp.name)
        self.api = Api.__new__(Api)
        self.api._window = None
        self.pack = Path(instance.pack_dir('demo'))
        self.release = {'id': 'new', 'version_number': '2.0', 'version_type': 'release',
                        'loaders': ['quilt'], 'game_versions': ['1.20.4'],
                        'files': [{'url': 'https://cdn.modrinth.com/test.mrpack'}]}

    def test_favorites_survive_selection_and_restart(self):
        item = self.api.installs_create({'name':'test', 'version':'1.21.1', 'loader':'fabric'})['data']
        key = 'inst:' + item['id']
        self.api.state_set({'favoriteInstalls': [key, key]})
        self.api.installs_select('ver:1.20.4|vanilla')
        self.api.installs_select(key)
        paths.init(paths.data())
        self.assertEqual(settings.get()['favoriteInstalls'], [key])
        self.assertEqual({x['key'] for x in self.api.installs_list()}, {key, 'ver:1.20.4|vanilla'})

    def test_selected_profile_edit_tracks_game(self):
        item = custom_installs.create('Test', '1.21.1', 'fabric')
        installs.select('inst:' + item['id'])
        result = self.api.installs_update({'id': item['id'], 'patch': {'version': '1.20.4', 'loader': 'quilt'}})
        current = settings.get()
        self.assertEqual(result['settings'], current)
        self.assertEqual((current['version'], current['loader']), ('1.20.4', 'quilt'))
        self.assertTrue(installs.list_installs(current)[0]['active'])
        self.assertIsNone(self.api.installs_delete(item['id'])['settings']['selectedInstall'])

    def test_custom_mod_does_not_spread(self):
        item = custom_installs.create('Test', '1.21.1', 'fabric')
        installs.select('inst:' + item['id'])
        with patch.object(modrinth, 'install', return_value=[]):
            self.assertTrue(self.api.modrinth_install({'id':'x', 'kind':'mod', 'slug':'demo'})['ok'])
        self.assertEqual(settings.get()['preferredMods'], [])

    def test_copy_includes_disabled_mod_and_index_not_worlds(self):
        item = custom_installs.create('я' * 40, '1.21.1', 'fabric')
        root = Path(custom_installs.dir_of(item))
        (root / 'mods-disabled').mkdir()
        for f in ('beluvu-installed.json', 'mods-disabled/off.jar', 'saves/world'):
            (root / f).write_bytes(b'data')
        copy = custom_installs.duplicate(item['id'])
        self.assertLessEqual(len(copy['name']), 40)
        dest = Path(custom_installs.dir_of(copy))
        self.assertTrue((dest / 'beluvu-installed.json').is_file())
        self.assertTrue((dest / 'mods-disabled/off.jar').is_file())
        self.assertFalse((dest / 'saves/world').exists())

    def test_failed_duplicate_is_not_listed(self):
        item = custom_installs.create('Test', '1.21.1', 'fabric')
        with patch('shutil.copytree', side_effect=OSError('disk full')), self.assertRaises(OSError):
            custom_installs.duplicate(item['id'])
        self.assertEqual(custom_installs.list_items(), [item])

    def test_all_versions_filter_only_applies_to_packs(self):
        settings.update({'version':'1.21.1', 'loader':'fabric'})
        with patch.object(modrinth, 'search_page') as search:
            for kind, expected in [('modpack',None), ('mod','1.21.1')]:
                self.api.modrinth_search({'kind':kind, 'allVersions':True})
                self.assertEqual(search.call_args.kwargs['mc'], expected)

    def test_missing_release_does_not_fall_back_to_latest(self):
        with patch.object(modrinth, 'fetch_json', return_value=[self.release]):
            self.assertEqual(self.api.packs_versions('demo')['items'][0]['mc'], ['1.20.4'])
            with self.assertRaises(ValueError):
                modrinth._pick_pack_version('demo', 'missing')

    def seed_pack(self):
        meta = {'id':'p', 'slug':'demo', 'title':'Demo', 'versionId':'old', 'versionName':'1.0',
                'mc':'1.21.1', 'loader':'fabric', 'files':['mods/old.jar']}
        (self.pack / 'pack.json').write_text(json.dumps(meta))
        (self.pack / 'mods-disabled').mkdir()
        for f in ['mods/old.jar','mods/custom.jar','mods-disabled/custom.jar','saves/world','config/demo.txt']:
            (self.pack / f).write_bytes(b'old')

    @staticmethod
    def download(url, dest, **kwargs):
        if url.endswith('.mrpack'):
            with ZipFile(dest, 'w') as archive:
                archive.writestr('modrinth.index.json', json.dumps({
                    'dependencies': {'minecraft':'1.20.4','quilt-loader':'1'},
                    'files':[{'path':'mods/new.jar', 'downloads':['https://cdn.modrinth.com/new.jar']}]
                }))
                archive.writestr('overrides/config/demo.txt', 'new')
                archive.writestr('overrides/saves/world', 'not a replacement')
        else:
            Path(dest).parent.mkdir(exist_ok=True)
            Path(dest).write_bytes(b'new')

    def update_pack(self, downloader):
        with patch.object(modrinth, 'fetch_json', return_value=[self.release]), \
             patch.object(modrinth, 'download', side_effect=downloader), \
             patch.object(modrinth, 'ensure_custom_skin_loader'):
            return self.api.packs_update({'id':'p','slug':'demo','title':'Demo','versionId':'new'})

    def test_failed_download_keeps_previous_install(self):
        self.seed_pack()

        def fail_file(url, dest, **kwargs):
            if url.endswith('.jar'):
                raise OSError('offline')
            self.download(url, dest, **kwargs)

        self.assertFalse(self.update_pack(fail_file)['ok'])
        for f in ['mods/old.jar','mods-disabled/custom.jar','saves/world','config/demo.txt']:
            self.assertEqual((self.pack / f).read_bytes(), b'old')
        self.assertEqual(modrinth.read_pack_meta(self.pack)['versionId'], 'old')

    def test_update_preserves_world_and_user_mods(self):
        self.seed_pack()
        installs.select('pack:demo')
        result = self.update_pack(self.download)
        self.assertTrue(result['ok'], result)
        self.assertFalse((self.pack / 'mods/old.jar').exists())
        self.assertEqual((self.pack / 'mods/new.jar').read_bytes(), b'new')
        for f in ['mods/custom.jar','mods-disabled/custom.jar','saves/world']:
            self.assertEqual((self.pack / f).read_bytes(), b'old')
        self.assertEqual((self.pack / 'config/demo.txt').read_bytes(), b'new')
        self.assertEqual(settings.get()['loader'], 'quilt')
        self.assertEqual(settings.get()['version'], '1.20.4')

    def test_failure_during_replacement_rolls_back(self):
        self.seed_pack()
        stage = self.pack.parent / 'stage'
        stage.mkdir()
        (stage / 'config').mkdir()
        (stage / 'config/demo.txt').write_bytes(b'new')
        (stage / 'pack.json').write_bytes(b'new')
        replace = os.replace

        def fail_meta(source, dest):
            if Path(source) == stage / 'pack.json':
                raise PermissionError()
            replace(source, dest)

        with patch.object(os, 'replace', side_effect=fail_meta), self.assertRaises(PermissionError):
            modrinth._apply_pack(str(self.pack), str(stage), ['mods/old.jar'])
        self.assertEqual((self.pack / 'config/demo.txt').read_bytes(), b'old')
        self.assertEqual((self.pack / 'mods/old.jar').read_bytes(), b'old')
        self.assertEqual(modrinth.read_pack_meta(self.pack)['versionId'], 'old')

