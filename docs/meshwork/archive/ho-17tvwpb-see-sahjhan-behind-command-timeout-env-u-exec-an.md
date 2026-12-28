---
id: ho-17tvwpb
title: "See sahjhan behind command, timeout, env -u, exec and nice in the Bash guard"
status: done
category: fixes
parent: ho-zbavnmz
discovered-from: ho-qexs1wn
relates: [ho-qexs1wn]
verify: contains tests/test_contract_commands.py /def test_[a-z0-9_]*behind_a_runner/
docs:
  - docs/ARCHITECTURE.md#enforcement-hooks
seq: 13
created: 2026-12-24T02:11Z
---

`_extract_sahjhan_subcmd` skips `nohup`, `env`, `!` and `VAR=x` before the
command name and nothing else. With any other command that runs its operand in
front, the segment reads as "not sahjhan" and every check on it is skipped: the
subcommand allowlist, `daemon stop`, and the event only a person may record.

Run through the hook on da02066, all allowed:

    command sahjhan event quiz_exhausted_resolved ...
    timeout 5 sahjhan event quiz_exhausted_resolved ...
    env -u FOO sahjhan event quiz_exhausted_resolved ...
    exec sahjhan event quiz_exhausted_resolved
    nice sahjhan event quiz_exhausted_resolved

The engine cannot catch that one. `quiz_exhausted_resolved` is unrestricted on
purpose, so the user can type it, and this guard is what keeps the agent out.

A lookup that runs nothing (`command -v sahjhan`) and a wrapped command that is
not sahjhan (`timeout 5 grep sahjhan x`) stay allowed.

## log
- 2026-12-24T02:11Z created
- 2026-12-24T02:11Z open→doing — claimed by claude (f2ede077-1ebe-481a-b054-b895568764e4)
- 2026-12-24T02:14Z doing→done — verify exit 0 @ da02066+10

## comments
- 2026-12-24T02:14Z [claude (f2ede077-1ebe-481a-b054-b895568764e4)] Closed for the 16 runners in _RUNNERS. A runner not in that table still hides the call, and so does a script that calls sahjhan. `_protocol_cache._segment_is_sahjhan` has its own, shorter list; it only decides which commands skip a check, so missing a runner there costs a check too many, not one too few.
