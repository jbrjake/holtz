---
id: ho-91dyt3h
title: Resolve a cd before judging where a shell write lands
category: fixes
parent: ho-zbavnmz
seq: 46
relates: [ho-6meqbzf]
verify: contains tests/test_bash_source_write_gate.py /def test_[a-z0-9_]*after_cd/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f3-the-shell-write-tdd-gate-judges-the-wrong-actor-and-misses-most-writes
status: done
created: 2026-12-23T18:06Z
---
`cd /tmp/x && cat > probe.py` is judged as a write to `probe.py` in the project,
because a relative target is resolved against the hook's cwd. 77 of the 99 TDD
refusals in tqdm run 2 name a scratch directory in the command: probes, mutants
and notes. A `cd` whose target cannot be read must still fail closed.

Done when the named test shows a write after `cd` to an out-of-tree directory
allowed, one after `cd` into the project judged, and one after `cd "$VAR"`
judged.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T17:37Z open→doing — claimed by claude (7d870018-9648-49d5-b8c3-2dbd151b5426)
- 2026-12-24T17:51Z doing→done — verify exit 0 @ 50a2a5f+12
