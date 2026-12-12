"""Обновление лаунчера. Версию и ссылку публикует администрация (launcher_latest в Supabase).
Ссылка ведёт на zip с папкой лаунчера (как dist\\BeluvuLauncher.zip). Файл скачивается только по https,
проверяется размер и SHA-256, распаковывается в соседнюю папку и подменяет всю папку приложения целиком.
Общие пути (ярлык, данные в %APPDATA%) при этом не трогаются."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

from . import coins, paths
from .config import APP_VERSION

MAX_SIZE = 1536 * 1024 * 1024
MAX_UNPACKED = 4 * 1024 * 1024 * 1024
EXE_NAME = 'BeluvuLauncher.exe'


class UpdateError(Exception):
    pass


def parse(v):
    m = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)', str(v or '').strip())
    if not m:
        raise UpdateError('Некорректная версия: ' + str(v))
    return tuple(int(x) for x in m.groups())


def is_newer(latest, current):
    return parse(latest) > parse(current)


def check():
    try:
        rel = coins._rpc('launcher_latest')
    except ValueError as e:
        raise UpdateError(str(e)) from None
    if not rel:
        return {'current': APP_VERSION, 'available': False}
    return {'current': APP_VERSION, 'available': is_newer(rel['version'], APP_VERSION),
            'latest': rel['version'], 'notes': rel.get('notes') or '', 'url': rel['url'],
            'sha256': rel['sha256'], 'size': int(rel['size'])}


def download(url, sha256, size, dest, on_progress=None):
    if not str(url).startswith('https://'):
        raise UpdateError('Обновление грузится только по https')
    if not (0 < int(size) <= MAX_SIZE):
        raise UpdateError('Недопустимый размер обновления')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + '.part'
    h = hashlib.sha256()
    got = 0
    req = urllib.request.Request(url, headers={'User-Agent': 'BeluvuLauncher'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r, open(part, 'wb') as f:
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                got += len(chunk)
                if got > int(size):
                    raise UpdateError('Файл больше заявленного размера')
                h.update(chunk)
                f.write(chunk)
                if on_progress:
                    on_progress(got, int(size))
    except OSError as e:
        raise UpdateError('Не удалось скачать обновление: ' + str(e)) from None
    if got != int(size):
        raise UpdateError('Файл скачан не полностью')
    if h.hexdigest() != str(sha256).lower():
        os.remove(part)
        raise UpdateError('Контрольная сумма не совпадает, обновление отменено')
    os.replace(part, dest)
    return dest


def safe_extract(zip_path, target):
    """Распаковка без выхода за папку target: абсолютные пути, '..' и диски отклоняются."""
    total = 0
    os.makedirs(target, exist_ok=True)
    real_root = os.path.realpath(target)
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            name = info.filename.replace('\\', '/')
            parts = [p for p in name.split('/') if p not in ('', '.')]
            if not parts:
                continue
            if name.startswith('/') or ':' in parts[0] or any(p == '..' for p in parts):
                raise UpdateError('В обновлении небезопасный путь, оно отклонено')
            dest = os.path.join(target, *parts)
            if not os.path.realpath(dest).startswith(real_root + os.sep):
                raise UpdateError('В обновлении небезопасный путь, оно отклонено')
            if info.is_dir() or name.endswith('/'):
                os.makedirs(dest, exist_ok=True)
                continue
            total += info.file_size
            if total > MAX_UNPACKED:
                raise UpdateError('Обновление слишком большое после распаковки')
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with z.open(info) as src, open(dest, 'wb') as out:
                shutil.copyfileobj(src, out, 1024 * 1024)


def find_root(folder):
    """Папка, где лежит BeluvuLauncher.exe: сама распакованная папка или её единственная вложенная."""
    if os.path.isfile(os.path.join(folder, EXE_NAME)):
        return folder
    subs = [os.path.join(folder, d) for d in os.listdir(folder) if os.path.isdir(os.path.join(folder, d))]
    for sub in subs:
        if os.path.isfile(os.path.join(sub, EXE_NAME)):
            return sub
    raise UpdateError('В обновлении нет ' + EXE_NAME)


CREATE_NO_WINDOW = 0x08000000


def spawn_hidden(cmd):
    """Запускает скрипт без окна консоли. DETACHED_PROCESS здесь не нужен: вместе с ним cmd открывал окно."""
    return subprocess.Popen(cmd, creationflags=CREATE_NO_WINDOW if sys.platform == 'win32' else 0,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            close_fds=True)


def app_dir():
    """Папка установленного лаунчера (там, где лежит exe). Вне собранной версии не работает."""
    if not getattr(sys, 'frozen', False):
        raise UpdateError('Автообновление работает только в собранной версии лаунчера')
    return os.path.dirname(os.path.abspath(sys.executable))


def swap_script(new_root, container, app, pid, exe_name=EXE_NAME):
    """Батник: ждёт выхода лаунчера, переносит старую папку в .old, новую ставит на её место,
    запускает. Если перенос не вышел, возвращает старую папку обратно. Сам себя удаляет."""
    old = app + '.old'
    return (
        '@echo off\r\n'
        'chcp 65001 >nul\r\n'
        'set /a waited=0\r\n'
        ':wait\r\n'
        f'tasklist /FI "PID eq {int(pid)}" 2>nul | find "{int(pid)}" >nul\r\n'
        'if errorlevel 1 goto swap\r\n'
        'set /a waited+=1\r\n'
        'if %waited% GEQ 30 goto kill\r\n'
        'ping -n 2 127.0.0.1 >nul\r\n'
        'goto wait\r\n'
        ':kill\r\n'
        f'taskkill /PID {int(pid)} /F >nul 2>nul\r\n'
        'ping -n 3 127.0.0.1 >nul\r\n'
        ':swap\r\n'
        f'if exist "{old}" rmdir /S /Q "{old}" >nul 2>nul\r\n'
        'set /a tries=0\r\n'
        ':move1\r\n'
        f'move /Y "{app}" "{old}" >nul 2>nul\r\n'
        'if errorlevel 1 (\r\n'
        '  set /a tries+=1\r\n'
        '  if %tries% GEQ 60 goto fail\r\n'
        '  ping -n 2 127.0.0.1 >nul & goto move1\r\n'
        ')\r\n'
        f'move /Y "{new_root}" "{app}" >nul 2>nul\r\n'
        'if errorlevel 1 (\r\n'
        f'  move /Y "{old}" "{app}" >nul 2>nul\r\n'
        f'  start "" "{app}\\{exe_name}"\r\n'
        '  goto fail\r\n'
        ')\r\n'
        # деинсталлятор установщика не входит в zip: переносим его из старой папки
        f'if exist "{old}\\unins000.exe" copy /Y "{old}\\unins000.exe" "{app}\\unins000.exe" >nul\r\n'
        f'if exist "{old}\\unins000.dat" copy /Y "{old}\\unins000.dat" "{app}\\unins000.dat" >nul\r\n'
        f'rmdir /S /Q "{container}" >nul 2>nul\r\n'
        f'rmdir /S /Q "{old}" >nul 2>nul\r\n'
        f'start "" "{app}\\{exe_name}"\r\n'
        'del "%~f0"\r\n'
        'exit /b 0\r\n'
        ':fail\r\n'
        'exit /b 1\r\n'
    )


def stage_and_apply(zip_path):
    """Распаковывает скачанный zip рядом с папкой лаунчера и запускает батник подмены."""
    import tempfile
    app = app_dir()
    parent = os.path.dirname(app)
    container = os.path.join(parent, os.path.basename(app) + '.new')
    if os.path.isdir(container):
        shutil.rmtree(container, ignore_errors=True)
    try:
        if not os.access(parent, os.W_OK):
            raise UpdateError('Нет прав на запись в папку лаунчера, переустанови его из установщика')
        safe_extract(zip_path, container)
        new_root = find_root(container)
    except (zipfile.BadZipFile, OSError) as e:
        shutil.rmtree(container, ignore_errors=True)
        raise UpdateError('Обновление повреждено: ' + str(e)) from None
    except UpdateError:
        shutil.rmtree(container, ignore_errors=True)
        raise
    bat_dir = tempfile.mkdtemp(prefix='beluvu-update-')
    bat = os.path.join(bat_dir, 'apply_update.bat')
    with open(bat, 'w', encoding='utf-8', newline='') as f:
        f.write(swap_script(new_root, container, app, os.getpid()))
    spawn_hidden(['cmd', '/c', bat])
    return bat


def zip_path():
    return os.path.join(paths.data(), 'update', 'BeluvuLauncher.zip')
