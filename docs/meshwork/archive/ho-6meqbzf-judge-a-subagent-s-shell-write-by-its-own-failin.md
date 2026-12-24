---
id: ho-6meqbzf
title: Judge a subagent's shell write by its own failing test
category: fixes
parent: ho-zbavnmz
seq: 18
verify: contains tests/test_bash_source_write_gate.py /def test_[a-z0-9_]*subagent_own_evidence/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f3-the-shell-write-tdd-gate-judges-the-wrong-actor-and-misses-most-writes
status: done
created: 2026-12-23T18:06Z
---
`_sahjhan_bootstrap.py:1200` calls `hook eval` without `--agent-id`.
`pre_tool_hook.py:140` passes it for Edit and Write. A subagent's `sed -i` is
therefore judged on the orchestrator's evidence: 40 of 99 refusals in tqdm run 2
hit a subagent that had recorded its failing test. By the same code, evidence
recorded by the orchestrator would open shell writes for every subagent.

Done when a `hook_e2e` test shows a subagent's own evidence opening its shell
write, a sibling's not opening it, and the orchestrator's not opening it.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T17:25Z open→doing — claimed by claude (7d870018-9648-49d5-b8c3-2dbd151b5426)
- 2026-12-24T17:27Z doing→done — verify exit 0 @ 705f871+5
