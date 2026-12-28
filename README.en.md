# Agent workspace configuration

[Русский](README.md)

Back up your current settings. Merge the [Codex](harness/AGENTS.md) or [Claude Code](harness/claude/CLAUDE.md) policy into your client instructions. Preserve local requirements and model choices. [Optional roles](harness/agents) require client support.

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
