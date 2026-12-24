---
id: ho-3d9fqrp
title: Keep enforcement on after a run sits idle for 30 minutes
category: fixes
parent: ho-zbavnmz
seq: 16
relates: [ho-kwfxx7s, ho-fjtbqef]
verify: "all(lacks enforcement/hooks/stop_hook.py /Consider cleaning up/, contains tests/test_protocol_enforcement.py /def test_[a-z0-9_]*stale_cache_compound_line/)"
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f2-enforcement-switches-off-after-a-30-minute-break
status: open
created: 2026-12-23T18:06Z
handoff: | # 2026-12-24T18:04Z claude (7d870018-9648-49d5-b8c3-2dbd151b5426)
  Not started. Two hooks to change; both paths read, neither probed.
  
  `enforcement/hooks/protocol_tracker.py` `main()`: the order is
  `is_sahjhan_cmd`
  (every segment is sahjhan) → `is_enforcement_fresh` returns → `git
  commit`
  branch → `contains_sahjhan_cmd` (any segment). A resume typed as `cd x
  &&
  sahjhan … transition resume | tail` on a stale cache stops at the
  second step,
  so nothing refreshes it. The `contains_sahjhan_cmd` call has to be
  reached on a
  stale cache, and the `git commit` branch must still come before it on a
  fresh
  one (`git commit && sahjhan status` registers its commit, #70 item 1).
  Decide
  what a `git commit && sahjhan …` line does on a stale cache and test
  it.
  
  `enforcement/hooks/stop_hook.py` `main()`: the stale branch warns before
  `_allow_while_agents_run` and `_allow_if_the_run_is_over` get to look,
  and its
  text ends "Consider cleaning up docs/holtz/.sahjhan/". That sentence
  goes. No
  test asserts it (`grep -rn "Consider cleaning up" enforcement tests`
  finds only
  the hook).
  
  The guard now refuses `rm`/`mv` of `.sahjhan/`, `runs/` and the rendered
  documents by any spelling, so an agent that follows that sentence is
  refused.
  The user is not.
  
  Tests: `tests/test_protocol_enforcement.py` for the tracker and
  `TestStopHook` in `tests/test_sahjhan_integration.py` for the stop hook.
  Run
  them with `scripts/venv-run.sh`. Both hooks are in
  `trusted-callers.toml`: run
  `bash scripts/hash-trusted-callers.sh` before any real-daemon test.
  
  A commit takes 6 to 8 minutes when the machine is loaded, because
  `pre-commit`
  tests the working tree. Build the next change in a `cp -Rc` copy
  meanwhile.
  Primer tests (`state_line()` empty, `TestPrimer`) fail under that load
  on a
  clean tree too.
---
After 30 minutes without a sahjhan command the cache is stale and the TDD gate,
commit gate, bash guard, event recording and Stop block all stand down.
`protocol_tracker.py:516` returns on a stale cache before the
`contains_sahjhan_cmd` branch (`:541`), so a resume typed as part of a longer
shell line does not bring them back. In tqdm run 2 that left 86, 96 and 110 Bash
calls unrecorded after three resumes.

`stop_hook.py:193` tests freshness before it looks for running agents, and tells
the user to consider deleting `docs/holtz/.sahjhan/`, the live audit. It did so
six times on a live or just-converged run.

Done when a sahjhan command inside a compound line refreshes a stale cache; the
Stop hook, on a stale cache with agents running, says what it says on a fresh
one; and no hook message suggests deleting audit state. Editing a daemon-calling
hook needs `scripts/hash-trusted-callers.sh`.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T18:04Z handoff by claude (7d870018-9648-49d5-b8c3-2dbd151b5426)
