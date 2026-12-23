---
id: ho-1kdcekx
title: Have each fixer check that its worktree starts from the audited branch
category: fixes
parent: ho-epbm8fs
seq: 20
verify: contains tests/test_fix_loop_worktree_merge.py /def test_[a-z0-9_]*starts_from_the_audited_branch/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f16-fix-worktrees-start-from-the-wrong-branch
status: open
created: 2026-12-23T18:06Z
---
Claude Code cut the worktrees from the repo's default branch, 119 commits away
from the one being audited. The first three fixers worked on the wrong code, and
one reported a live finding as fixed. `phase-fix-loop.md` Step A names the branch
only for the merge at the end.

Teach a first step that puts the worktree on the audited branch before anything
is read, and a check that fails if it is not. Check what the installed Claude Code
does with a configured base before writing the text.

Done when the step is taught first, and a test on the doc's own order holds it
there.

## log
- 2026-12-23T18:06Z created
