"""Export the maintained shared files and portable policy; never export config or state."""
import argparse
import os
from pathlib import Path
import re

from portable import validate_text

ROOT = Path(__file__).resolve().parents[1]
ROLES = {'agents/' + name + '.toml' for name in ('astra-architect', 'luna-worker', 'sol-reviewer')}
PAYLOAD = {
    'skills/clear-writing/SKILL.md',
    'skills/clear-writing/references/en.md',
    'skills/clear-writing/references/ru.md',
    'skills/codex-setup/SKILL.md',
    'skills/codex-setup/agents/openai.yaml',
    'skills/efficient-execution/SKILL.md',
    'skills/efficient-execution/agents/openai.yaml',
    'skills/project-memory/SKILL.md',
    'skills/project-memory/agents/openai.yaml',
    'skills/product-work/SKILL.md',
    'skills/product-work/references/case-evidence.md',
    'skills/product-work/references/discovery.md',
    'skills/product-work/references/delivery.md',
    'skills/product-work/references/domain-language.md',
    'skills/product-work/references/market.md',
    'skills/product-work/references/metrics.md',
    'skills/product-work/references/questionnaire.md',
    'skills/product-work/references/strategy.md',
    'tools/product-work/metrics.py',
    'tools/visual-review-page/page.html',
    'tools/visual-review-page/serve.py',
}


def check_payload(files):
    from posixpath import normpath, dirname, join
    expected = {'harness/' + key for key in PAYLOAD}
    if expected != {key for key in files if key.startswith(('harness/skills/', 'harness/tools/'))}:
        raise ValueError('Files differ from the publication list')
    for key, data in files.items():
        text = data.decode('utf-8-sig').replace('\r\n', '\n')
        validate_text(text)
        if key.endswith('/SKILL.md'):
            name = key.split('/')[-2]
            if not text.startswith(f'---\nname: {name}\ndescription:') or '\n---\n' not in text:
                raise ValueError(f'Invalid skill metadata: {key}')
        if key.endswith('.md'):
            for target in re.findall(r'\]\(([^)# ]+)', text):
                if '://' not in target and normpath(join(dirname(key), target)) not in files:
                    raise ValueError(f'Broken local reference in {key}')


def portable_policy(policy):
    policy = policy.split('\n## GitHub synchronization')[0].rstrip() + '\n'
    policy = re.sub(r'- Use Unsnooze for a recovery checkpoint when needed\..*?checkpoint save --stdin`\n',
        '- If a recovery tool is installed, use its local checkpoint command when needed. Do not copy another machine\'s paths.\n',
        policy, flags=re.S)
    return policy


def export(source):
    if (source / 'AGENTS.md').is_symlink():
        raise ValueError('Linked export source')
    policy = (source / 'AGENTS.md').read_text(encoding='utf-8-sig')
    policy = portable_policy(policy)
    files = {'harness/AGENTS.md': policy.encode('utf-8'),
             'harness/claude/CLAUDE.md': policy.replace('# Codex working policy', '# Claude working policy').encode('utf-8')}
    for key in sorted(ROLES):
        role = source / key
        if role.is_symlink() or role.parent.is_symlink() or role.resolve().parent != source.resolve() / 'agents':
            raise ValueError(f'Linked role: {key}')
        files['harness/' + key] = role.read_bytes()
    for group, name in sorted({tuple(key.split('/')[:2]) for key in PAYLOAD}):
        parent = source / group
        folder = parent / name
        if parent.is_symlink() or folder.is_symlink() or folder.resolve().parent != parent.resolve():
            raise ValueError(f'Linked export directory: {name}')
        for path in folder.rglob('*'):
            rel = path.relative_to(folder)
            if path.is_symlink() or not path.resolve().is_relative_to(folder.resolve()):
                raise ValueError(f'Linked export file: {rel}')
            if not path.is_file() or any(p.startswith('.') or p == '__pycache__' for p in rel.parts):
                continue
            key = path.relative_to(source).as_posix()
            if key not in PAYLOAD:
                raise ValueError(f'Unlisted export file: {key}')
            files[f'harness/{key}'] = path.read_bytes()
    check_payload(files)
    return files

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--codex-home', type=Path, default=Path(os.environ.get('CODEX_HOME', Path.home() / '.codex')))
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    files = export(args.codex_home)
    changes = []
    for relative, content in files.items():
        target = ROOT / relative
        if not target.is_file() or target.read_bytes() != content:
            changes.append(relative)
            if not args.check:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
    # Do not silently delete extra files: maintainers review removals explicitly.
    extra = [p.relative_to(ROOT).as_posix() for group in ('skills', 'tools')
             for p in (ROOT / 'harness' / group).rglob('*')
             if p.is_file() and '__pycache__' not in p.parts and p.relative_to(ROOT).as_posix() not in files]
    for relative in changes:
        print(('DIFF ' if args.check else 'UPDATED ') + relative)
    for relative in extra:
        print('REVIEW EXTRA ' + relative)
    if not changes and not extra:
        print('Shared files and portable policies match the local source.')
    raise SystemExit(1 if extra or (args.check and changes) else 0)

if __name__ == '__main__':
    main()
