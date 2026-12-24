---
id: ho-m0q2r0j
title: "Say a run is over when an update to holtz ends it, and let the turn end"
status: done
category: functional
parent: ho-07tawnn
relates: [ho-2ahqnhv]
verify: contains tests/test_config_seal_on_run_ledger.py /def test_[a-z0-9_]*turn_may_end/
docs:
  - skills/holtz/SKILL.md
  - enforcement/hooks/primer.py
seq: 0
created: 2026-12-24T14:45Z
---

From sahjhan 0.29.2 a run ledger is sealed to the config it was made under, so
an update to holtz that changes `enforcement/` ends any run made before it:
every command on that run except `query` exits 2 with `config integrity
violation`. `ledger create --from run N --activate` opens no other ledger and
still works.

Driven through the registered hooks with a real daemon, 0.29.1 against 0.29.2,
the plugin replaced by a copy with one transition added:

- A project whose audit is finished: the primer was silent. It now says
  `ENFORCEMENT FAILURE — STOP IMMEDIATELY` on every prompt.
- An unfinished run: the Stop hook blocks every turn end with "you must
  complete the audit protocol", and no command can advance that run.
- After any sahjhan command, `pre_tool_hook` refuses each Write and names
  `sahjhan reseal`, which the Bash guard denies.
- `sahjhan status`, the first command SKILL.md teaches for a prior run, exits 2
  and the skill names no next step.

Wanted: a finished run stays silent and blocks nothing. An unfinished one is
reported as ended, the turn may end, and the way on is the next run.

## log
- 2026-12-24T14:45Z created
- 2026-12-24T14:54Z open→doing — claimed by claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)
- 2026-12-24T14:54Z doing→done — verify exit 0 @ 3f7fe1b+14

## comments
- 2026-12-24T14:54Z [claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)] Built. _common.run_is_over is the one text, read by the primer, the Stop hook and exit_enforcement_error. A finished or never-started run (DAEMON_CLEANUP_STATES, read from status-cache.json) is silent and blocks nothing. An unfinished one is reported as over and the turn may end. The Stop hook asks the engine (status --no-gates) only on its way to a block; any other refusal leaves the block standing. Eight one-line breaks each turned red only the tests they should.
