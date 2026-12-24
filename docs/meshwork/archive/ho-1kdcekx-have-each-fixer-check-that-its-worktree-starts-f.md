---
id: ho-1kdcekx
title: Have each fixer check that its worktree starts from the audited branch
category: fixes
parent: ho-epbm8fs
seq: 20
verify: contains tests/test_fix_loop_worktree_merge.py /def test_[a-z0-9_]*starts_from_the_audited_branch/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f16-fix-worktrees-start-from-the-wrong-branch
status: done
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
- 2026-12-24T19:53Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T19:53Z doing→done — verify exit 0 @ da16683+5

## comments
- 2026-12-24T19:53Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] Claude Code 2.1.358 cuts an agent's worktree from origin/<default-branch> by default (worktree.baseRef: fresh); head means the checkout's HEAD. Seen in the binary and in one headless run. The taught step sets the worktree itself, so it is right under either setting. Not done: having holtz-start write worktree.baseRef=head into the project's settings, which would also cover a fixer that skips step 0.
