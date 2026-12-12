"""Удаление лаунчера с этого компьютера. Аккаунт на сервере остаётся: войти можно по нику и паролю.

Лаунчер не может стереть сам себя, пока работает, поэтому батник ждёт выхода процесса,
удаляет данные (и, если выбрано, игру со сборками), затем папку самого лаунчера.
Если лаунчер поставлен установщиком (есть unins000.exe), удаление отдаём ему: он уберёт ярлыки и записи.
"""
import os
import sys

from . import paths

# Что лежит в папке данных и принадлежит лаунчеру (настройки, Java, логи, скины, обновления, ключ аккаунта)
LAUNCHER_ITEMS = ('settings.json', 'java', 'logs', 'skins', 'update', 'install.id')
# Игра: общие версии/библиотеки и папки сборок с модами и сохранениями
GAME_ITEMS = ('minecraft', 'instances')


def _rm_lines(path, is_dir):
    if is_dir:
        return f'if exist "{path}" rmdir /S /Q "{path}"\r\n'
    return f'if exist "{path}" del /F /Q "{path}"\r\n'


def script(data_dir, app_dir, pid, remove_games):
    """Текст батника. app_dir — папка установленного лаунчера, None, если запущен не из собранной версии."""
    items = list(LAUNCHER_ITEMS) + (list(GAME_ITEMS) if remove_games else [])
    lines = [
        '@echo off\r\n',
        'chcp 65001 >nul\r\n',
        'set /a waited=0\r\n',
        ':wait\r\n',
        f'tasklist /FI "PID eq {int(pid)}" 2>nul | find "{int(pid)}" >nul\r\n',
        'if errorlevel 1 goto remove\r\n',
        'set /a waited+=1\r\n',
        'if %waited% GEQ 30 goto kill\r\n',
        'ping -n 2 127.0.0.1 >nul\r\n',
        'goto wait\r\n',
        ':kill\r\n',
        f'taskkill /PID {int(pid)} /F >nul 2>nul\r\n',
        'ping -n 3 127.0.0.1 >nul\r\n',
        ':remove\r\n',
    ]
    for name in items:
        p = os.path.join(data_dir, name)
        lines.append(_rm_lines(p, is_dir=not name.endswith('.json') and name != 'install.id'))
    # если папка данных пуста, убираем и её
    lines.append(f'rmdir "{data_dir}" >nul 2>nul\r\n')
    if app_dir:
        unins = os.path.join(app_dir, 'unins000.exe')
        # установщик Inno Setup сам уберёт файлы, ярлыки и запись в «Программы и компоненты»
        lines.append(f'if exist "{unins}" (\r\n')
        lines.append(f'  "{unins}" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART\r\n')
        lines.append(')\r\n')
        # иначе убираем папку сами; она может держаться несколько секунд, поэтому повторяем
        lines.append('set /a tries=0\r\n')
        lines.append(':app\r\n')
        lines.append(f'if exist "{app_dir}" rmdir /S /Q "{app_dir}" >nul 2>nul\r\n')
        lines.append(f'if exist "{app_dir}" (\r\n')
        lines.append('  set /a tries+=1\r\n')
        lines.append('  if %tries% GEQ 60 goto done\r\n')
        lines.append('  ping -n 2 127.0.0.1 >nul & goto app\r\n')
        lines.append(')\r\n')
    lines.append(':done\r\n')
    lines.append('del "%~f0"\r\n')
    return ''.join(lines)


def start(remove_games, data_dir=None, app_dir=None):
    """Запускает батник. Возвращает путь к нему. Вне собранной версии трогает только папку данных."""
    import subprocess
    import tempfile
    data_dir = data_dir or paths.data()
    if app_dir is None and getattr(sys, 'frozen', False):
        app_dir = os.path.dirname(os.path.abspath(sys.executable))
    bat_dir = tempfile.mkdtemp(prefix='beluvu-uninstall-')
    bat = os.path.join(bat_dir, 'uninstall.bat')
    with open(bat, 'w', encoding='utf-8', newline='') as f:
        f.write(script(data_dir, app_dir, os.getpid(), remove_games))
    import subprocess
    subprocess.Popen(['cmd', '/c', bat], creationflags=0x08000000 if sys.platform == 'win32' else 0,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    return bat
