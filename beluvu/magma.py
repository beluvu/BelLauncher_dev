"""Magma Core launcher profiles built from the pinned Beluvu fork."""
import json
import os
from pathlib import Path
import shutil

from . import paths
from .util import file_hash

ROOT = Path(paths.resource_root()) / 'agent' / 'magma'
VERSION = '0.20.1-magma.2'
SHA256 = 'e9ada02ab52d4bcde694280fc415a831ae59d2133b0249e05577b94de789ebc2'
MATRIX = json.loads((ROOT / 'matrix.json').read_text(encoding='utf-8'))['versions']


def check(mc):
    if mc not in MATRIX:
        raise ValueError('Magma Core поддерживает релизы Minecraft от 1.20.2 до 26.3')


def profile(mc):
    check(mc)
    data = json.loads((ROOT / (mc + '.json')).read_text(encoding='utf-8'))
    if data['inheritsFrom'] != mc or data['id'] != f'magma-core-{VERSION}-{mc}':
        raise ValueError('Повреждён профиль Magma Core')
    filename = f'magma-core-{VERSION}.jar'
    dest = Path(paths.root(), 'libraries', 'io', 'github', 'magma', 'magma-core', VERSION, filename)
    if file_hash(dest, 'sha256') != SHA256:
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix('.part')
        try:
            shutil.copyfile(ROOT / filename, tmp)
            if file_hash(tmp, 'sha256') != SHA256:
                raise ValueError('Не совпала контрольная сумма Magma Core. Переустанови лаунчер.')
            os.replace(tmp, dest)
        finally:
            tmp.unlink(missing_ok=True)
    title = ROOT / 'magma-title.jar'
    if title.is_file():
        data['arguments']['jvm'].append('-Dfabric.addMods=' + str(title.resolve()))
    return data

