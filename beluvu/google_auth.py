"""Google OAuth с PKCE. Токены Supabase не передаются в WebView и не записываются на диск."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import secrets
import threading
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen
import webbrowser

from . import coins
from .config import SUPABASE_KEY, SUPABASE_URL

HOST, PORT = '127.0.0.1', 43821
CALLBACK = f'http://{HOST}:{PORT}/callback'
_lock = threading.Lock()
_cancel = threading.Event()
_pending = None


def _request(path, payload=None, token=None):
    headers = {'apikey': SUPABASE_KEY, 'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    data = json.dumps(payload).encode() if payload is not None else None
    try:
        with urlopen(Request(SUPABASE_URL + path, data=data, headers=headers), timeout=15) as response:
            return json.load(response)
    except HTTPError as exc:
        if path.startswith('/rest/') and exc.code == 400:
            try:
                error = json.loads(exc.read()).get('message', '')
            except ValueError:
                error = ''
            if error and len(error) <= 150:
                raise ValueError(error) from None
        raise ValueError('Не удалось подтвердить вход через Google. Попробуй снова.') from None
    except (OSError, ValueError):
        raise ValueError('Нет ответа от сервера входа. Проверь подключение.') from None


def _challenge(verifier):
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')


class Callback(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # код авторизации не должен попадать в журнал

    def setup(self):
        super().setup()
        self.connection.settimeout(2)

    def do_GET(self):
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        if (self.headers.get('Host') != f'{HOST}:{PORT}' or url.path != '/callback'
                or not ('code' in query or 'error' in query)):
            self.send_error(404)
            return
        self.server.result = query
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.end_headers()
        self.wfile.write('<title>Beluvu Launcher</title><h2>Вернись в Beluvu Launcher</h2>Эту вкладку можно закрыть.'.encode())


def _authorize():
    if not _request('/auth/v1/settings').get('external', {}).get('google'):
        raise ValueError('Вход через Google пока не включён на сервере Beluvu. Попробуй позже.')
    verifier = secrets.token_urlsafe(64)
    query = urlencode({'provider':'google', 'redirect_to':CALLBACK, 'code_challenge':_challenge(verifier),
                       'code_challenge_method':'s256', 'prompt':'select_account'})
    try:
        server = HTTPServer((HOST, PORT), Callback)
    except OSError:
        raise ValueError('Порт входа 43821 занят. Закрой второе окно лаунчера и повтори.') from None
    with server:
        server.timeout = 0.4
        server.result = None
        deadline = time.monotonic() + 180
        if not webbrowser.open(SUPABASE_URL + '/auth/v1/authorize?' + query):
            raise ValueError('Не получилось открыть браузер.')
        while not server.result and not _cancel.is_set() and time.monotonic() < deadline:
            server.handle_request()
        if _cancel.is_set() or not server.result or 'error' in server.result:
            raise ValueError('Вход отменён или время ожидания истекло.')
        code = server.result['code'][0]
    result = _request('/auth/v1/token?grant_type=pkce', {'auth_code':code, 'code_verifier':verifier})
    if not result.get('access_token'):
        raise ValueError('Не удалось подтвердить вход.')
    return result['access_token']


def _complete(token, *, link=False, nick=None):
    global _pending
    args = {'p_link':link, 'p_nick':nick, 'p_key':coins._wallet_key() if link or nick else None}
    result = _request('/rest/v1/rpc/social_google', args, token)
    if result.get('needsNick'):
        _pending = (token, time.monotonic() + 300)
        return {'needsNick':True}
    if not result.get('nick') or not result.get('key'):
        raise ValueError('Сервер не подтвердил профиль.')
    coins.set_account_key(result['key'])
    _pending = None
    return {'nick':result['nick'], 'registered':True}


def sign_in(link=False):
    global _pending
    if not _lock.acquire(blocking=False):
        raise ValueError('Вход уже выполняется.')
    try:
        _pending = None
        _cancel.clear()
        token = _authorize()
        if _cancel.is_set():
            raise ValueError('Вход отменён.')
        return _complete(token, link=link)
    finally:
        _lock.release()


def cancel():
    global _pending
    _cancel.set()
    _pending = None
    return True


def register(nick):
    global _pending
    with _lock:
        if not _pending or time.monotonic() >= _pending[1]:
            _pending = None
            raise ValueError('Сначала войди через Google.')
        nick = str(nick or '').strip()
        if not nick:
            raise ValueError('Введи ник.')
        return _complete(_pending[0], nick=nick)

