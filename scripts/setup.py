"""Install the reviewed Codex baseline without executing payload scripts."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import sys
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
sync = runpy.run_path(str(HERE / 'sync-local.py'))
SHARED = sync['PAYLOAD'] | sync['ROLES'] | {'AGENTS.md'}
STATE = '.codex-setup/state.json'


def digest(data):
    return None if data is None else sha256(data).hexdigest()


def safe(root, key):
    parts = key.split('/')
    path = root
    for part in parts:
        if (not part or (part.startswith('.') and part not in ('.codex-setup', '.agents'))
                or part.endswith((' ', '.')) or re.search(r'[\\:<>"|?*\x00-\x1f]', part)):
            raise ValueError(f'Unsafe file name: {key}')
        path = path / part
        if path.is_symlink() or path.resolve() != path:
            raise ValueError(f'Linked path: {key}')
    return path


def destination(home, key):
    if key == STATE or key in SHARED:
        return safe(home, key)
    group, *parts = key.split('/')
    if group not in ('agent-skills', 'skills', 'tools') or len(parts) < 2:
        raise ValueError(f'Unexpected target: {key}')
    if group == 'agent-skills':
        parent = home.parent if home.name == '.codex' else home
        return safe(parent, '.agents/skills/' + '/'.join(parts))
    return safe(home, key)


def payload(personal):
    root = HERE.parent / 'harness'
    files = {key: safe(root, key).read_bytes().replace(b'\r\n', b'\n') for key in SHARED}
    sync['check_payload']({'harness/' + k: v for k, v in files.items()})
    if personal:
        root = personal.resolve()
        manifest = json.loads(safe(root, 'manifest.json').read_text(encoding='utf8'))
        if not isinstance(manifest, dict) or not manifest:
            raise ValueError('Missing personal files')
        seen = {key.casefold() for key in files}
        for key, expected in manifest.items():
            if key.casefold() in seen or key.split('/')[0] not in ('skills', 'tools', 'agent-skills'):
                raise ValueError(f'Duplicate or reserved path: {key}')
            seen.add(key.casefold())
            data = safe(root, 'payload/' + key).read_bytes()
            if digest(data) != expected:
                raise ValueError(f'Personal file differs from manifest: {key}')
            files[key] = data
    return files


def read(path):
    return path.read_bytes() if path.exists() else None


def write(path, data):
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    try:
        if path.name == 'impeccable' and data.startswith(b'#!'):
            os.chmod(tmp.name, 0o700)
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def transaction(home, changes):
    done = []
    try:
        for key, (before, after) in changes.items():
            path = destination(home, key)
            if read(path) != before:
                raise ValueError(f'Concurrent modification: {key}')
            write(path, after)
            done.append((path, before))
    except BaseException:
        for path, before in reversed(done):
            write(path, before)
        raise


def rollback(home, backup):
    if not re.fullmatch('[a-f0-9]{32}', backup or ''):
        raise ValueError('Expected the backup ID printed by apply')
    folder = safe(home, '.codex-setup/backups/' + backup)
    log = json.loads(safe(folder, 'changes.json').read_text(encoding='utf8'))
    changes = {}
    for key, (old, new) in log.items():
        current = read(destination(home, key))
        original = None if old is None else safe(folder, 'files/' + key).read_bytes()
        if digest(current) != new or digest(original) != old:
            raise ValueError(f'Changed since installation or damaged backup: {key}')
        changes[key] = current, original
    transaction(home, changes)
    print('Restored', backup)


def install(home, files, apply):
    saved = read(destination(home, STATE))
    state = json.loads(saved or b'{}')
    changes = {}
    conflicts = []
    for key, data in sorted(files.items()):
        before = read(destination(home, key))
        if before is not None:
            current = before.replace(b'\r\n', b'\n')
            if current == data.replace(b'\r\n', b'\n'):
                state[key] = digest(before)
                continue
            if key == 'AGENTS.md' and sync['portable_policy'](current.decode('utf-8-sig')) == data.decode():
                # Keep device-only instructions outside installer ownership.
                state.pop(key, None)
                continue
            if digest(before) != state.get(key):
                conflicts.append(key)
                print('CONFLICT', key)
                continue
        print('ADD' if before is None else 'UPDATE', key)
        changes[key] = before, data
        state[key] = digest(data)
    print(f'{len(files)} files, {len(changes)} changes, {len(conflicts)} conflicts')
    if conflicts:
        return 2
    if not apply:
        return int(bool(changes))
    encoded = json.dumps(state, sort_keys=True, indent=2).encode()
    if saved != encoded:
        changes[STATE] = saved, encoded
    save_and_apply(home, changes)
    return 0


def save_and_apply(home, changes):
    if changes:
        backup = uuid.uuid4().hex
        folder = safe(home, '.codex-setup/backups/' + backup)
        log = {}
        for key, (before, after) in changes.items():
            if before is not None:
                write(safe(folder, 'files/' + key), before)
            log[key] = digest(before), digest(after)
        write(folder / 'changes.json', json.dumps(log, indent=2).encode())
        print('Backup ID:', backup)
        transaction(home, changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check', 'apply', 'rollback'])
    parser.add_argument('backup', nargs='?')
    parser.add_argument('--personal', type=Path)
    parser.add_argument('--codex-home', type=Path, default=os.environ.get('CODEX_HOME') or Path.home() / '.codex')
    args = parser.parse_args()
    home = args.codex_home.expanduser().resolve()
    if args.action == 'rollback':
        return rollback(home, args.backup)
    if args.backup:
        parser.error('Only rollback accepts a backup ID')
    return install(home, payload(args.personal), args.action == 'apply')


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError) as error:
        sys.exit(f'Setup stopped: {error}')
