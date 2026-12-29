---
name: codex-setup
description: Install, compare, update or roll back the shared Codex setup across devices. Use for moving rules, skills, roles and helper scripts between machines or maintaining the GitHub baseline.
---

# Codex setup

Find the checkout of [agent-workspace-inspector](https://github.com/antuzinski/agent-workspace-inspector). Check its origin, branch and working tree. Update a clean main with a fast-forward when requested. A scheduled Git sync only changes the checkout.

From the checkout use `python scripts/setup.py check` to compare files. For the owner's private additions include `--personal PATH` pointing to the separate private checkout. Use `apply` for authorized installation and repeat `check`. Preserve local conflicts, credentials, device paths, models and unrelated skills. Use `rollback ID` for the printed backup on the same device. Verify actual skill selection in a fresh session before claiming activation.

For a list of installed helpers, read the local tools/catalog/README.md when present. For Claude Code, merge harness/claude/CLAUDE.md manually after saving the original. Remove old hooks or limits only after checking their origin and authorization.

For publication the direction reverses. Run `python scripts/sync-local.py` and its `--check` mode, review only intended shared changes and follow the owner's publication rules. Never copy a private overlay into the public repository. Keep Unsnooze and scheduled Git synchronization independent.
