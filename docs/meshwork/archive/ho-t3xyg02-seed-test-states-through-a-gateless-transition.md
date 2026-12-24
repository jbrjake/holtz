---
id: ho-t3xyg02
title: Seed test states through a gateless transition
parent: ho-07tawnn
category: fixes
seq: 11
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f1-completing-a-lens-runs-none-of-its-gates
verify: "all(exists tests/seeded_plugin.py, lacks tests/test_amplification_breaker.py /\"event\". \"state_transition\"/, lacks tests/test_stale_sweep.py /\"event\". \"state_transition\"/, lacks tests/two_actors.py /\"event\". \"state_transition\"/, lacks tests/test_e2e_audit_flow.py /\"event\". \"state_transition\"/)"
status: done
created: 2026-12-24T01:33Z
---
sahjhan 0.29.1 refuses `sahjhan event state_transition` (sahjhan ba07c5f). 17
call sites in 11 test files use it to put a ledger in the state under test, and
201 tests go through them (sahjhan's count, sj-mm3twaj). No hook, script or
skill file uses it.

Replace it with a transition that has no gates, in a copy of `enforcement/`
made for the test. Two engine facts shape the copy:

- The ledger is sealed to its config at `init`, so the copy is used from `init`
  on; a ledger cannot be seeded under one config and driven under another.
- The daemon authenticates a hook by its path under `--config-dir`, so a daemon
  on the copy trusts only the copy's hooks. Tests that drive hooks against it
  run the copy's, with `CLAUDE_PLUGIN_ROOT` naming the copy.

Coverage for those runs is recorded against the copy's paths and has to be
mapped back to `enforcement/`.

Works on 0.29.0 and 0.29.1, so it lands before the pin.

## log
- 2026-12-24T01:33Z created
- 2026-12-24T01:33Z open→doing — claimed by claude (f2ede077-1ebe-481a-b054-b895568764e4)
- 2026-12-24T01:42Z doing→done — verify exit 0 @ 811d17e+20

## comments
- 2026-12-24T01:42Z [claude (f2ede077-1ebe-481a-b054-b895568764e4)] Built as tests/seeded_plugin.py and the seeded_daemon fixture. real_daemon is unchanged and still runs the shipped config. The 17 call sites are gone; the 22 files that go through them pass on 0.29.0 (458 tests, run per file). One test needed a fix_start event: the hand-written row had been supplying the project, run and auditor that fix_commit emits. Coverage of hooks run from the copy is mapped back by [tool.coverage.paths]; without it protocol_tracker.py reads 0% where it reads 49% with it. test_lens_scoped_completion TestNonVacuity reads a run ledger under a second config, which works only because run ledgers carry no config seal (ask ho-2ahqnhv); it has to change when that ask is adopted.
