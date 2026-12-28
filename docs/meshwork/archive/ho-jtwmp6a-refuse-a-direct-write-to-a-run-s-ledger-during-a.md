---
id: ho-jtwmp6a
title: Refuse a write to a run's ledger or a rendered document however its path is spelled
status: done
category: fixes
discovered-from: ho-1jw1ezr
verify: contains tests/test_bootstrap_read_guard.py /def test_[a-z0-9_]*writing_to_a_ledger/
docs:
  - docs/ARCHITECTURE.md#enforcement-hooks
seq: 9
created: 2026-12-24T16:52Z
---

During an audit `_sahjhan_bootstrap.py` refuses a write to
`docs/holtz/.sahjhan/` and to every rendered document. It allows each of these
onto the run's own ledger:

    echo x >> docs/holtz/runs/1/ledger.jsonl
    cp a docs/holtz/runs/1/ledger.jsonl
    mv a docs/holtz/runs/1/ledger.jsonl
    Write docs/holtz/runs/1/ledger.jsonl

Probed by piping PreToolUse events to the hook. Only sahjhan writes there.
`bash_guard.py` records the change as a permanent violation after the fact, so
the agent finds out when the run can no longer converge.

`docs/holtz/runs/` cannot simply join `MANAGED_DATA`. The interpreter and
out-of-tree-script checks refuse any code that names an entry on that list, and
an audit reads its ledger from scripts: 274 distinct commands in the tqdm
transcripts name `docs/holtz/runs` or a `ledger.jsonl`. `sed -n` and `perl -ne` are refused by name too.

## log
- 2026-12-24T16:52Z created
- 2026-12-24T17:00Z open→doing — claimed by claude (7d870018-9648-49d5-b8c3-2dbd151b5426)
- 2026-12-24T17:16Z doing→done — verify exit 0 @ fab2f04+7

## comments
- 2026-12-24T17:01Z [claude (7d870018-9648-49d5-b8c3-2dbd151b5426)] Probed on fab2f04, wider than filed. The guard on rendered documents reads
  only the spelling `docs/holtz/X`, so these are allowed onto PUNCHLIST.md too:
  an absolute path under `>`, `tee`, `cp`, `mv` and `dd`; `mv a ./docs/holtz/…`;
  `cd docs/holtz && echo x > PUNCHLIST.md`; `cp docs/holtz/archive/old/*.md
  docs/holtz/`. Write and Edit on the absolute path are allowed whenever the
  session's cwd is a subdirectory, because both PreToolUse hooks join the
  managed path to cwd and not to the project root. One fix covers both kinds of
  file, so the task now names both.
