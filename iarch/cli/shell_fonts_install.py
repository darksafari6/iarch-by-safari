#!/usr/bin/env python3
# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Install bundled shell fonts without overwriting user files.

Inputs: bundled fonts and an absolute HOME. Outputs: paths newly created under
HOME/.local/share/fonts/iarch, one per line. Existing identical files are left
alone; foreign files and symlinks are refused. This never enables a shell.
"""
import os
import secrets
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = ('ui', 'mono', 'display', 'rounded')
MAX_ASSET_BYTES = 8 * 1024 * 1024


def _font_directory(home):
    home = Path(home)
    if not home.is_absolute() or '\n' in str(home) or '\r' in str(home):
        raise ValueError('HOME must be an absolute, single-line path')
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(home, flags)
    try:
        for name in ('.local', 'share', 'fonts', 'iarch'):
            try:
                os.mkdir(name, 0o755, dir_fd=fd)
            except FileExistsError:
                pass
            child = os.open(name, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        if os.fstat(fd).st_uid != os.getuid():
            raise ValueError('font directory must be owned by the current user')
        return fd, home / '.local/share/fonts/iarch'
    except BaseException:
        os.close(fd)
        raise


def _existing(fd, name):
    try:
        file_fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
    except FileNotFoundError:
        return None
    try:
        info = os.fstat(file_fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_ASSET_BYTES:
            raise ValueError(f'unsafe existing font asset: {name}')
        with os.fdopen(file_fd, 'rb', closefd=False) as stream:
            return stream.read(MAX_ASSET_BYTES + 1)
    finally:
        os.close(file_fd)


def install(home, source=None):
    source = Path(source) if source is not None else ROOT / 'assets/fonts'
    assets = {}
    for family in FAMILIES:
        for filename, suffix in (('regular.ttf', '.ttf'), ('OFL.txt', '-OFL.txt')):
            data = (source / family / filename).read_bytes()
            if not data or len(data) > MAX_ASSET_BYTES:
                raise ValueError(f'invalid bundled font asset: {family}/{filename}')
            assets['iarch-' + family + suffix] = data
    fd, directory = _font_directory(home)
    created = []
    try:
        # Check every existing destination before changing any asset.
        for name, data in assets.items():
            previous = _existing(fd, name)
            if previous is not None and previous != data:
                raise ValueError(f'refusing to overwrite a different font asset: {directory / name}')
        for name, data in assets.items():
            if _existing(fd, name) is not None:
                continue
            # A temporary in the target directory plus link creates the final
            # name atomically and cannot replace a racing user-created file.
            temp_name = '.iarch-font-' + secrets.token_hex(16)
            temp_fd = os.open(temp_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                              0o600, dir_fd=fd)
            try:
                with os.fdopen(temp_fd, 'wb') as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                    os.fchmod(stream.fileno(), 0o644)
                os.link(temp_name, name, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
                info = os.stat(name, dir_fd=fd, follow_symlinks=False)
                created.append((name, info.st_ino, info.st_dev))
            finally:
                os.unlink(temp_name, dir_fd=fd)
        os.fsync(fd)
        return [directory / name for name, _, _ in created]
    except Exception:
        # Remove only unchanged files from this attempt. A foreign or edited
        # destination is preserved even if another writer raced the installer.
        for name, inode, device in reversed(created):
            try:
                info = os.stat(name, dir_fd=fd, follow_symlinks=False)
                if (info.st_ino, info.st_dev) == (inode, device) and _existing(fd, name) == assets[name]:
                    os.unlink(name, dir_fd=fd)
            except (OSError, ValueError):
                pass
        raise
    finally:
        os.close(fd)


def main():
    try:
        for path in install(os.environ.get('HOME', '')):
            print(path)
        return 0
    except (ValueError, OSError) as exc:
        print(f'shell fonts: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
