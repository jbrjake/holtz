---
id: ho-1jw1ezr
title: Deny moving or deleting a run's ledger and rendered documents during an audit
status: open
category: fixes
verify: contains tests/test_bootstrap_read_guard.py /def test_[a-z0-9_]*moving_a_ledger/
docs:
  - docs/ARCHITECTURE.md#enforcement-hooks
seq: 8
created: 2026-12-24T14:59Z
handoff: | # 2026-12-24T15:20Z claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)
  Not started. The body lists four commands the Bash guard should refuse
  and
  does not; I probed them by piping PreToolUse events to
  `enforcement/hooks/_sahjhan_bootstrap.py`. The same file already refuses
  `rm`
  of a rendered document, a redirect onto one and `cp`/`mv` onto one, so
  start
  from the code that says "removes protected path" and "copies/moves to
  protected path". A move's source is the missing half.
  
  `tests/test_archive_a_run.py` drives the archive step SKILL.md teaches.
  It has
  to stay green, and `recon/`, `audit/`, `justine/` and `MERGE-REPORT.md`
  have to
  stay movable.
  
  The tree: sahjhan 0.29.2 is pinned and seals a run to its config, so a
  test
  that reads a run under a second config is refused. Make the run under
  the
  config you read it with (`tests/seeded_plugin.py`). A daemon dying is
  reported
  only when a run is under way: a test that kills one calls `run_start`
  first.
  
  Use `scripts/venv-run.sh`; a bare `python3` may be another project's.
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
- 2026-12-24T15:20Z handoff by claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)
