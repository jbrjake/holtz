---
id: ho-7tajz6p
title: Archive a run without putting violations on the next one
status: done
category: fixes
verify: contains tests/test_archive_a_run.py /def test_[a-z0-9_]*next_run/
docs:
  - skills/holtz/SKILL.md
seq: 1
created: 2026-12-24T14:59Z
---

SKILL.md's resume item 4 archives a run by moving its files out of
`docs/holtz/`. The engine tracks the five documents it renders and every ledger
under `runs/`, so once they are gone `bash_guard.py` records a
`protocol_violation` for each. The check runs again after the next Bash call,
by which time the next run is active, so the violations land on that run too.
They are permanent and `converge` gates on `no_violations`: an audit started
with "start fresh" can never finish, and nothing says why until the end.

Reproduced on 0.29.1 and 0.29.2 through the registered hooks: run 1 with one
finding, `sahjhan status`, archive, `ledger create --from run 2 --activate`,
`run_start`, one more Bash call. Moved: 2 violations on run 2. Copied: 0.

Wanted: the skill copies the rendered documents, moves the rest and leaves
`runs/` alone, and a test drives that text and reads the next run's ledger.

## log
- 2026-12-24T14:59Z created
- 2026-12-24T14:59Z open→doing — claimed by claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)
- 2026-12-24T15:02Z doing→done — verify exit 0 @ 707a075+5

## comments
- 2026-12-24T15:02Z [claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)] SKILL.md item 4 now copies the five rendered documents, moves the run's other files and leaves runs/ and .sahjhan/ in place. tests/test_archive_a_run.py builds the copy from that text and reads run 2's ledger: 0 violations, against 2 when the files are moved. The guard still lets an agent move or delete them: ho-1jw1ezr.
