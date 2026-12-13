import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from beluvu import util, launch


def response(data):
    r = io.BytesIO(data)
    r.headers = {'Content-Length': '4'}
    return r


@patch('beluvu.util.time.sleep')
class Downloads(unittest.TestCase):
    def test_timeout_truncation_and_retry(self, sleep):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d, 'test.jar')
            with patch.object(util, '_stream', side_effect=[TimeoutError(), response(b'12'), response(b'1234')]) as stream:
                util.download('https://example.org/test.jar', target, sha1=hashlib.sha1(b'1234').hexdigest())
            self.assertEqual(stream.call_count, 3)
            self.assertEqual(target.read_bytes(), b'1234')
            self.assertFalse(list(Path(d).glob('*.part')))

    def test_preserve_file(self, sleep):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d, 'test.jar')
            target.write_bytes(b'old')
            with patch.object(util, '_stream', side_effect=lambda *a: response(b'1234')):
                with self.assertRaisesRegex(util.HttpError, '3 попытки'):
                    util.download('https://example.org/test.jar', target, sha1='bad')
            self.assertEqual(target.read_bytes(), b'old')
            self.assertFalse(list(Path(d).glob('*.part')))

    def test_identical_resources_share_one_download(self, sleep):
        obj = {'hash':'abcdef', 'size':2}
        with tempfile.TemporaryDirectory() as d, patch.object(launch.paths, 'root', return_value=d), \
                patch.object(launch, 'file_hash', return_value='ok'), patch.object(launch, 'download') as get, \
                patch.object(launch, 'read_json', return_value={'objects':{'one':obj,'two':obj}}):
            launch.prepare_assets({'assetIndex':{'id':'1','sha1':'ok'}}, lambda *a: None)
            self.assertEqual(get.call_count, 1)
