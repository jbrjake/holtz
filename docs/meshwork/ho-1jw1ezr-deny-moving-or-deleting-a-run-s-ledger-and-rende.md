---
id: ho-1jw1ezr
title: Deny moving or deleting a run's ledger and rendered documents during an audit
status: open
category: fixes
verify: contains tests/test_bootstrap_read_guard.py /def test_[a-z0-9_]*moving_a_ledger/
docs:
  - docs/ARCHITECTURE.md#enforcement-hooks
seq: 3
created: 2026-12-24T14:59Z
---

During an audit `_sahjhan_bootstrap.py` denies `rm docs/holtz/PUNCHLIST.md`, a
redirect onto it, and `cp x docs/holtz/PUNCHLIST.md`. It allows each of these:

    mv docs/holtz/PUNCHLIST.md docs/holtz/archive/
    mv docs/holtz/*.md docs/holtz/archive/
    mv docs/holtz/runs/1 docs/holtz/archive/
    rm -rf docs/holtz/runs

The first two take a rendered document away, which `bash_guard.py` then records
as a permanent violation the agent was never warned about. The last two remove
the run's ledger. Probed on 707a075 by piping PreToolUse events to the hook.

A move's source is a removal, and `docs/holtz/runs` is not on the protected
list by itself. Look at both. Nothing taught may start failing: the skill files
move `recon/`, `audit/`, `justine/` and `MERGE-REPORT.md` into the archive.

## log
- 2026-12-24T14:59Z created
