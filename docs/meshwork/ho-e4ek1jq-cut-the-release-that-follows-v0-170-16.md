---
id: ho-e4ek1jq
title: Cut the release that follows v0.170.16
status: doing
category: release
needs: [ho-rd1k5xm, ho-75nbkaf, ho-1dcgf15, ho-8xy0qsd]
verify: contains CHANGELOG.md /## \[0\.(170\.(1[7-9]|[2-9][0-9])|(17[1-9]|1[89][0-9])\.[0-9]+)\] - 20[0-9][0-9]-/
docs:
  - CLAUDE.md#cutting-a-release
seq: 2
created: 2026-12-08T01:10Z
claimed-by: claude (7c031498-e8e3-4931-b087-47fedddf2953)
---

Jon, 2026-12-07, in session: "ok i'm good now with the readme and release
notes. commit the readme. leave the release notes as is. next session we'll
cut a release so we can get this tested in tqdm."

The notes are approved as they stand in RELEASE-NOTES-v0.170.49.md at the
repo root, untracked; the owner may have edited them before approving, so
use the file as it is. They are written against v0.170.16 for dev at 0.170.49.
If a feat: or fix: lands first, the version moves: the title, both table
headers, the upgrading line and the Full Changelog link move with it.
ho-rd1k5xm (this task's needs) closes once they are attached there.

Steps are CLAUDE.md's "Cutting a Release": pre-release check (the full
suite runs there, once), changelog via `scripts/generate-changelog.py
--write`, release PR dev → main, CI green on the PR, merge with the notes as
the merge-commit body (`gh pr merge --body-file`, no trailers; the PR
description carries the attribution line), and the release Action tags it.
Push over HTTPS with gh as the credential helper; SSH to origin is refused
from this machine. Nothing after v0.170.16 is pushed.

Expected on CI before anything else: TestTheOptionTablesMatchTheInterpreters
fails on ubuntu-latest's ruby and node, and its message names each option to
measure and add (ho-nkq5p22's handoff).

tqdm audit run 2 (ho-nkq5p22) needs this release.

## log
- 2026-12-08T01:10Z created
- 2026-12-08T01:14Z open→doing — claimed by claude (7c031498-e8e3-4931-b087-47fedddf2953)

## comments
- 2026-12-08T01:42Z [claude (7c031498-e8e3-4931-b087-47fedddf2953)] Owner, 2026-12-07, in session. Asked whether to fix CI's two defects (ho-75nbkaf post-commit's sed -i '' under GNU sed; ho-1dcgf15 the ruby 3.x options), moving the version 0.170.49 -> 0.170.51, and carry the release through: "Fix both, then release". Asked whether to change the approved notes' five version references to v0.170.51 in the tracked attachment: "Versions + ruby line" -- the versions, plus `ruby --backtrace-limit 5 x.rb` added to the interpreter-options row of the Bash-checks table; the diff is shown before the merge.
- 2026-12-08T02:31Z [claude (7c031498-e8e3-4931-b087-47fedddf2953)] Release PR #89 (dev at d57a897 after gh pr update-branch, an ancestry-only merge of main's 32d6e19; git diff e946a68 d57a897 is empty). Push CI 47969462932: success. PR CI 47969470594: failure, only in 'Contract test sync check' (PR-only): eight skill/reference files changed since v0.170.16 with no change to test_contract_commands.py or contract_gate.py. contract_gate.py extracts every sahjhan command from every markdown file under skills/ and runs each through the hooks and the engine's field check; against v0.170.16's skill files it extracts 85, against HEAD's 85. The one added is a9c0913's 'event iteration_complete' line, which the gate extracts and field-checks (31 event commands, 0 failing); the one removed is '! sahjhan daemon stop'. The one new python command taught, findings.py list --all, was already taught in merge-protocol.md at v0.170.16. No contract test needs updating; the next commit carries [skip-contract], the check's documented escape (precedent d96664a).
