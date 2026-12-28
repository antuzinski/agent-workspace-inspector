"""Export the maintained shared skills and portable policy; never export config or state."""
import argparse
import os
from pathlib import Path
import re

from portable import validate_text

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ('clear-writing', 'code-workflow', 'completion-review', 'decision-review', 'final-answer-review', 'product-work',
          'research-workflow', 'visual-review-page')


PAYLOAD = {f'{name}/SKILL.md' for name in SKILLS} | {
    'clear-writing/references/en.md', 'clear-writing/references/ru.md',
    'code-workflow/references/diagnosing-bugs.md', 'code-workflow/references/task-slicing.md',
    'visual-review-page/assets/page.html', 'visual-review-page/scripts/serve.py',
    'product-work/scripts/metrics.py',
    *(f'product-work/references/{name}.md' for name in
      ('domain-language', 'market', 'metrics', 'questionnaire', 'strategy')),
}


def check_payload(files):
    from posixpath import normpath, dirname, join
    expected = {'harness/skills/' + key for key in PAYLOAD}
    if expected != {key for key in files if key.startswith('harness/skills/')}:
        raise ValueError('Skill files differ from the publication list')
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


def export(source):
    if (source / 'AGENTS.md').is_symlink() or (source / 'skills').is_symlink():
        raise ValueError('Linked export source')
    policy = (source / 'AGENTS.md').read_text(encoding='utf-8-sig')
    policy = policy.split('\n## GitHub synchronization')[0].rstrip() + '\n'
    policy = re.sub(r'- Use Unsnooze for a recovery checkpoint when needed\..*?checkpoint save --stdin`\n',
        '- If a recovery tool is installed, use its local checkpoint command when needed. Do not copy another machine\'s paths.\n',
        policy, flags=re.S)
    files = {'harness/AGENTS.md': policy.encode('utf-8'),
             'harness/claude/CLAUDE.md': policy.replace('# Codex working policy', '# Claude working policy').encode('utf-8')}
    for name in SKILLS:
        folder = source / 'skills' / name
        if folder.is_symlink() or folder.resolve().parent != (source / 'skills').resolve():
            raise ValueError(f'Linked skill: {name}')
        if not (folder / 'SKILL.md').is_file():
            raise FileNotFoundError(folder / 'SKILL.md')
        for path in folder.rglob('*'):
            rel = path.relative_to(folder)
            if path.is_symlink() or not path.resolve().is_relative_to(folder.resolve()):
                raise ValueError(f'Linked skill file: {rel}')
            if not path.is_file() or any(p.startswith('.') or p == '__pycache__' for p in rel.parts):
                continue
            key = f'{name}/{rel.as_posix()}'
            if key not in PAYLOAD:
                raise ValueError(f'Unlisted skill file: {key}')
            data = path.read_bytes()
            files[f'harness/skills/{key}'] = data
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
    extra = [p.relative_to(ROOT).as_posix() for p in (ROOT / 'harness/skills').rglob('*')
             if p.is_file() and '__pycache__' not in p.parts and p.relative_to(ROOT).as_posix() not in files]
    for relative in changes:
        print(('DIFF ' if args.check else 'UPDATED ') + relative)
    for relative in extra:
        print('REVIEW EXTRA ' + relative)
    if not changes and not extra:
        print('Shared skills and portable policies match the local source.')
    raise SystemExit(1 if extra or (args.check and changes) else 0)

if __name__ == '__main__':
    main()
