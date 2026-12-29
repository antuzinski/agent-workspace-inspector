# Agent workspace configuration

[Русский](README.md)

## Install for Codex

Use Git and Python 3.10 or later. From the checkout run

```sh
python scripts/setup.py check
python scripts/setup.py apply
python scripts/setup.py check
```

This installs the [Codex policy](harness/AGENTS.md), [three roles](harness/agents), two helpers and five skills for [project memory](harness/skills/project-memory/SKILL.md), [batch processing and context management](harness/skills/efficient-execution/SKILL.md), [editing](harness/skills/clear-writing/SKILL.md), [product decisions](harness/skills/product-work/SKILL.md) and [setup](harness/skills/codex-setup/SKILL.md). Role models require client support. Verify skill discovery in a new chat.

Check exits with 0 for a match, 1 for differences or 2 for conflicts. Conflicts block all writes. Review and save your local edits before resolving conflicts. Setup does not prune extra files. Use `python scripts/setup.py rollback ID` with the printed backup ID. Changes made after installation block rollback.

The default is CODEX_HOME or ~/.codex. To isolate a test use `--codex-home PATH/.codex`. For a trusted private bundle add `--personal PATH` to check and apply. The installer verifies payload files against SHA-256 in manifest.json. Targets are skills, tools and the adjacent .agents/skills folder. For a home with a custom name, .agents lives inside it. Backups and tracking data stay in .codex-setup. The installer leaves credentials, config.toml and history alone.

Back up your instructions and manually merge the [Claude Code policy](harness/claude/CLAUDE.md) if needed.

## Standalone tools

- [Gross profit, margin, CAC and cohort payback](harness/tools/product-work/metrics.py)
- To collect local feedback, save the [template](harness/tools/visual-review-page/page.html) as `index.html` in a dedicated directory, replace the examples and run `python harness/tools/visual-review-page/serve.py PATH` with that directory.

Remove only confirmed settings and hooks from the old baseline. [Unsnooze](unsnooze/README.md) is installed separately. Built-in tools and plugins are managed by the client.

## Maintenance

After authorized local changes run

```sh
python scripts/sync-local.py
python scripts/sync-local.py --check
python -m unittest discover -s tests
```

The source defaults to the local Codex home. Use `--codex-home PATH` for another directory. The script exports portable policies and the files listed in `PAYLOAD`. Review the diff before publishing. Keep private data, reports and backups local. Restore originals or use Git history to roll back. Verify activation in a fresh session.
