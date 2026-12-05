# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Enumerate local desktop entries without interpreting Exec or invoking a shell.

Inputs are XDG application directories. Results are bounded metadata, never
commands. Activation resolves the ID again and delegates to gtk-launch using
an argument vector. No remote search or clipboard access is performed.
"""
import configparser
import os
import re
import shutil
import subprocess
from pathlib import Path

from iarch.lib.launcher_search import rank

MAX_FILES = 20000
MAX_ENTRY_BYTES = 262144
MAX_RESULTS = 100
DESKTOP_ID = re.compile(r'^[A-Za-z0-9_.+-]{1,250}\.desktop$')


def application_dirs(env=None):
    env = os.environ if env is None else env
    home = env.get('HOME', '')
    if not home or not Path(home).is_absolute():
        raise ValueError('HOME must be an absolute path')
    user = env.get('XDG_DATA_HOME') or str(Path(home) / '.local/share')
    if not Path(user).is_absolute():
        user = str(Path(home) / '.local/share')
    system = env.get('XDG_DATA_DIRS') or '/usr/local/share:/usr/share'
    roots = [user] + [part for part in system.split(':') if part and Path(part).is_absolute()]
    return [Path(part) / 'applications' for part in roots[:32]]


def entries(env=None):
    """Follow XDG precedence; higher-priority hidden entries suppress lower ones."""
    found = {}
    visited = 0
    for root in application_dirs(env):
        if not root.is_dir() or root.is_symlink():
            continue
        for base, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not (Path(base) / d).is_symlink())
            for name in sorted(files):
                if not name.endswith('.desktop'):
                    continue
                visited += 1
                if visited > MAX_FILES:
                    return [value for value in found.values() if value]
                path = Path(base) / name
                identifier = str(path.relative_to(root)).replace(os.sep, '-')
                if not DESKTOP_ID.fullmatch(identifier) or identifier in found:
                    continue
                # Claim precedence even for a broken/hidden file; do not expose
                # a different lower-priority desktop file with the same ID.
                found[identifier] = None
                try:
                    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_ENTRY_BYTES:
                        continue
                    parser = configparser.ConfigParser(interpolation=None, strict=True)
                    parser.optionxform = str
                    with path.open(encoding='utf-8') as stream:
                        parser.read_file(stream)
                    item = parser['Desktop Entry']
                    if item.get('Type') != 'Application' or item.getboolean('Hidden', fallback=False) or item.getboolean('NoDisplay', fallback=False):
                        continue
                    label = item.get('Name', '').strip()
                    if not label or len(label) > 200 or any(ord(c) < 32 for c in label):
                        continue
                    icon = item.get('Icon', '').strip()[:200]
                    found[identifier] = {'id': identifier, 'name': label, 'icon': icon}
                except (OSError, UnicodeError, configparser.Error, ValueError, KeyError):
                    continue
    return [value for value in found.values() if value]


def search(query, env=None, limit=30):
    return rank(query, entries(env), limit=limit)


def launch(identifier, env=None, popen=subprocess.Popen):
    if not isinstance(identifier, str) or not DESKTOP_ID.fullmatch(identifier):
        raise ValueError('invalid application ID')
    if not any(item['id'] == identifier for item in entries(env)):
        raise ValueError('application is no longer available')
    environment = os.environ if env is None else env
    executable = shutil.which('gtk-launch', path=environment.get('PATH'))
    if not executable:
        raise ValueError('gtk-launch is not installed')
    try:
        popen([executable, identifier], env=dict(environment), stdin=subprocess.DEVNULL,
              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError as exc:
        raise ValueError('application launcher could not start') from exc
    return {'requested': True, 'id': identifier}
