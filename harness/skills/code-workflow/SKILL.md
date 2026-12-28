---
name: code-workflow
description: Engineering workflow for repository exploration, debugging unclear causes, non-trivial implementation, refactoring, multi-file changes, and behavior verification. Tiny explicit reversible edits can be handled directly.
---

# Code workflow

Trace the affected path and reproduce failures where practical. Preserve existing behavior outside scope, including validation, security and accessibility. Prefer a small coherent change using existing dependencies. Verify through the narrowest meaningful flow and build when required.

Read [diagnosis](references/diagnosing-bugs.md) for unclear or recurring failures and [task slicing](references/task-slicing.md) when dividing substantial work. Document a decision only when costly to reverse, hard to infer and made among real alternatives. Include the tradeoff and when to revisit it.
