"""Сеть, загрузка файлов с проверкой хеша, чтение/запись JSON. Только стандартная библиотека."""
import hashlib
import http.client
import threading
import time
import tempfile
import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request

UA = 'BeluvuLauncher/1.0.0 (contact: beluvu-launcher@local)'

try:  # certifi есть в сборке PyInstaller, но не обязателен
    import certifi
    _SSL = ssl.create_default_context(cafile=certifi.where())
except Exception:  # noqa: BLE001
    _SSL = ssl.create_default_context()


class HttpError(Exception):
    pass


def _open(url, headers=None, timeout=30, data=None, method=None):
    h = {'User-Agent': UA}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h, data=data, method=method)
    try:
        return urllib.request.urlopen(req, timeout=timeout, context=_SSL)
    except urllib.error.HTTPError as e:
        raise HttpError(f'HTTP {e.code}: {url}') from None


def fetch_json(url, headers=None, timeout=30):
    h = {'Accept': 'application/json'}
    if headers:
        h.update(headers)
    with _open(url, h, timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def post_json(url, body, timeout=30):
    data = json.dumps(body).encode('utf-8')
    h = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    with _open(url, h, timeout, data=data, method='POST') as r:
        return json.loads(r.read().decode('utf-8'))


_pool = threading.local()


def _stream(url, timeout):
    # Один TLS-канал на рабочий поток для тысяч небольших ресурсов.
    if url.startswith('https://resources.download.minecraft.net/') and not _proxy:
        conn = getattr(_pool, 'conn', None)
        if conn is None:
            conn = http.client.HTTPSConnection('resources.download.minecraft.net',
                                               timeout=timeout, context=_SSL)
            _pool.conn = conn
        conn.request('GET', urllib.parse.urlsplit(url).path, headers={'User-Agent': UA})
        response = conn.getresponse()
        if response.status == 200:
            return response
        response.close()
        conn.close()
        _pool.conn = None
    return _open(url, None, timeout)


_proxy = urllib.request.getproxies().get('https')


def download(url, dest, sha1=None, sha512=None, on_progress=None, timeout=15):
    """Тайм-аут одного чтения. Повторяем временные сбои, не заменяя рабочий файл."""
    dest = os.fspath(dest)
    folder = os.path.dirname(dest) or '.'
    os.makedirs(folder, exist_ok=True)
    for attempt in range(3):
        tmp = None
        try:
            checks = [(hashlib.new(algo), expected.lower()) for algo, expected
                      in (('sha1', sha1), ('sha512', sha512)) if expected]
            with _stream(url, timeout) as r, tempfile.NamedTemporaryFile(
                    dir=folder, suffix='.part', delete=False) as f:
                tmp = f.name
                total = int(r.headers.get('Content-Length') or 0)
                got = 0
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
                    got += len(chunk)
                    for digest, _ in checks:
                        digest.update(chunk)
                    if on_progress:
                        on_progress(got, total)
            if total and got != total:
                raise HttpError('Неполная загрузка')
            for digest, expected in checks:
                if digest.hexdigest() != expected:
                    raise HttpError('Не совпала контрольная сумма ' + digest.name)
            os.replace(tmp, dest)
            tmp = None
            return
        except (OSError, http.client.HTTPException, HttpError) as exc:
            conn = getattr(_pool, 'conn', None)
            if conn:
                conn.close()
                _pool.conn = None
            if str(exc).startswith(('HTTP 400:', 'HTTP 401:', 'HTTP 403:', 'HTTP 404:')):
                raise
            if attempt == 2:
                host = urllib.parse.urlsplit(url).hostname
                raise HttpError(f'Не удалось скачать {os.path.basename(dest)} с {host} за 3 попытки: {exc}') from exc
        finally:
            if tmp:
                _rm(tmp)
        time.sleep(0.5 * (attempt + 1))


def file_hash(path, algo):
    try:
        h = hashlib.new(algo)
        with open(path, 'rb') as f:
            for block in iter(lambda: f.read(1024 * 1024), b''):
                h.update(block)
        return h.hexdigest()
    except OSError:
        return None


def read_json(path, fallback=None):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return fallback


def write_json(path, data):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _rm(path):
    try:
        os.remove(path)
    except OSError:
        pass


def rm_rf(path):
    import shutil
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path, ignore_errors=True)
    else:
        _rm(path)


def quote(s):
    return urllib.parse.quote(str(s), safe='')
