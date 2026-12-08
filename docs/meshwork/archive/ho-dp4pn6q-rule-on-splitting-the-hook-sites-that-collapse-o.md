---
id: ho-dp4pn6q
title: Rule on splitting the hook sites that collapse OSError and TimeoutExpired
category: rulings
labels: [owner-call]
seq: 180
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w13--items-37--17-the-primers-silent-degrade-and-the-ordering-that-hides-daemon-death
status: done
created: 2026-10-20T19:35Z
verify: contains docs/meshwork/ho-dp4pn6q-rule-on-splitting-the-hook-sites-that-collapse-o.md /^- 2026-\d\d-\d\d owner ruled/
---
The load-flaky hook family (`TestPrimer`, `TestPrimerWithMockBinary`,
`TestProtocolTrackerDaemonTeardown`, `test_source_write_allowed_once_gate_satisfied`,
and others) surfaces as `ENFORCEMENT DEGRADED: Hook eval subprocess failed`,
from an `except (OSError, subprocess.TimeoutExpired)` that collapses the two.
They call for opposite responses: a timeout says load or a wedged daemon, an
`OSError` says the binary or socket is wrong. W13 split the primer's own
handler, and its one captured occurrence named `TimeoutExpired` on a trivial
`/bin/sh` mock — machine load, for that site only.

Five sites still collapse the pair at `1f72d30`, all in `enforcement/hooks/`:
`pre_tool_hook.py:180`, `bash_guard.py:84` and `:184`,
`_protocol_cache.py:597`, `_sahjhan_bootstrap.py:1113`. (`bash_guard.py:132`
catches the same pair but already records `type(exc).__name__`.) W13's section
calls them "the four remaining" — count before acting. Two
(`_protocol_cache.py:597`, `bash_guard.py:184`) return `None`/`set()` silently
and need a stderr line rather than a message.

Folding them into item 17 was put and declined (Jon, 2026-09-04); they stay a
separate, deliberately-untaken step. If taken: instrumentation only — no
timeout change in the same commit, or the next green run is unattributable.
`bash_guard.py`'s `timeout=10` is pinned by quiz-bank entry `[52]`, and these
are daemon-calling hooks, so `scripts/hash-trusted-callers.sh` must rerun.

Closes on a dated line the owner appends to this file.

- 2026-11-17 owner ruled: delegated, "they seem like decisions you can make, some of them?" (session `6c8e018e`). Decided by the session: split the five sites, instrumentation only, no timeout change; built as ho-hgdy3td.

## log
- 2026-10-20T19:35Z created
- 2026-11-17T23:28Z open→done — verify exit 0 @ 9ba246d+26

## comments
- 2026-10-28T18:25Z [claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)] Two more occurrences, in the full suite run on 2026-10-28 (3333 passed, 7 failed; 5 were a test-env leak fixed separately). Both are /bin/sh stand-ins at sites this task names. test_enforcement_predicates.py::TestQueryNamedPredicate::test_the_first_value_decides[[{"v": "TRUE"}]-True] got None, through _protocol_cache.py:597's collapsed except. test_lower_tail.py::TestRowGTheViolationRecord::test_a_recorded_write_is got 'ENFORCEMENT DEGRADED: Manifest verify failed', through bash_guard.py:84. Both classes passed 5 of 5 alone right after (17 tests each run). No other pytest was running when checked after the run; whether one ran during it is unknown. About 30 minutes earlier the session had vendored ~500 MB of sahjhan 0.28.3 binaries, the syspolicyd first-exec stall the dont-bisect memory describes. Not established which. Production code unchanged, per this ruling.
