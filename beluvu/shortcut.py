"""Ярлык лаунчера на рабочем столе. Создаётся один раз при первом запуске собранной версии.
Путь к exe передаётся через переменные окружения, а не через текст скрипта, поэтому пробелы и кириллица
в путях не ломают PowerShell и не дают внедрить команды."""
import os
import subprocess
import sys

from . import paths

NAME = 'Beluvu Launcher'
MARKER = 'shortcut.done'
CREATE_NO_WINDOW = 0x08000000

_PS = (
    "$d = [Environment]::GetFolderPath('Desktop');"
    "$lnk = Join-Path $d ($env:BLV_NAME + '.lnk');"
    "$sh = New-Object -ComObject WScript.Shell;"
    "$s = $sh.CreateShortcut($lnk);"
    "$s.TargetPath = $env:BLV_TARGET;"
    "$s.WorkingDirectory = $env:BLV_DIR;"
    "$s.IconLocation = $env:BLV_TARGET + ',0';"
    "$s.Description = $env:BLV_NAME;"
    "$s.Save();"
    "Write-Output $lnk"
)


def _marker_path():
    return os.path.join(paths._need(), MARKER)


def already_done():
    return os.path.isfile(_marker_path())


def build_command(powershell='powershell'):
    return [powershell, '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-Command', _PS]


def build_env(target):
    env = dict(os.environ)
    env['BLV_NAME'] = NAME
    env['BLV_TARGET'] = target
    env['BLV_DIR'] = os.path.dirname(target)
    return env


def create(target, run=subprocess.run):
    """Создаёт ярлык. Возвращает путь к .lnk или бросает RuntimeError."""
    if not target or not os.path.isfile(target):
        raise RuntimeError('Не найден exe для ярлыка')
    r = run(build_command(), env=build_env(target), capture_output=True, text=True,
            timeout=60, creationflags=CREATE_NO_WINDOW)
    if r.returncode != 0:
        raise RuntimeError('PowerShell не смог создать ярлык: ' + (r.stderr or '').strip()[:300])
    return (r.stdout or '').strip()


def ensure_once(run=subprocess.run):
    """Если собрано в exe и ярлык ещё не создавали, создаём и ставим отметку.
    Из исходников (python main.py) ничего не делает. Ошибку не показываем: это не критично."""
    if not getattr(sys, 'frozen', False):
        return False
    # поставлен установщиком: ярлыки создал он (с учётом выбора пользователя)
    if os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(sys.executable)), 'unins000.exe')):
        return False
    if already_done():
        return False
    try:
        create(sys.executable, run=run)
    except (RuntimeError, OSError, subprocess.SubprocessError):
        return False
    try:
        with open(_marker_path(), 'w', encoding='utf-8') as f:
            f.write('ok')
    except OSError:
        pass
    return True
