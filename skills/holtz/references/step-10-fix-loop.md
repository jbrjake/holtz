# Step 10: TDD Fix Loop — Detailed Procedures

Read this file at the start of Step 10. This file is shared by Holtz and Justine — the fix process is disciplined regardless of how findings were discovered.

**Division of labour (orchestrator vs. fix subagent).** Each finding's investigation, authoring, and verification is delegated to a **fix subagent** that works in **its own worktree** (`isolation: "worktree"`); the **orchestrator** merges and records (see [phase-fix-loop.md](phase-fix-loop.md) → Per-Item Fix Procedure). The triage flowchart and paths below describe what the **subagent** does inside its own context — reading code, forming and testing hypotheses, then running the enforced TDD sequence: writing the reproduction test, recording `test_failed_before_fix`, writing the fix, running the suite, and hardening. The subagent is under the **same enforcement the orchestrator is** — the TDD pre-edit gate fires on its edits too, **keyed on the actor** that recorded the failing test, so a sibling's failing test does not open it and the subagent must run Sahjhan to unblock its own fix edit. It **commits once in its own worktree**, rebases onto the branch it was given, records the suite green last, and returns a compact result (root cause, blast-radius node, test names, the recorded green) and a triage verdict. It runs no `transition` except `fix_commit` to clear its own pending-commit block. The orchestrator then `git merge --ff-only`, validates by reading the ledger, and runs `fix_commit`. This keeps the read/reason-heavy work out of the main context (the ~300K budget) while the branch and protocol state stay linear in the orchestrator.

## Triage Flowchart

```dot
digraph {
  rankdir=TB
  node [shape=box]
  read [label="Re-read worklist\n(findings.py list)"]
  triage [label="Triage item\nby category"]
  fast [label="Fast Path\n(test→fix→commit)"]
  investigate [label="Investigation Path\n(layers→confidence→fix)"]
  cantrepro [label="Can't-Reproduce Path\n(widen→bisect→defer)"]
  defer [label="Priority Deferral\n(LOW or MEDIUM budget)"]
  harden [label="Per-Fix Hardening\n(edges+regression)"]
  blast [label="Blast Radius Analysis\n(impact graph 2-hop)"]
  next [label="Next item"]

  read -> triage
  triage -> fast [label="test/doc/design\nor deterministic bug"]
  triage -> investigate [label="intermittent\nor theoretical bug"]
  triage -> cantrepro [label="repro test\nunexpectedly passes"]
  triage -> defer [label="LOW severity\nor MEDIUM with budget"]
  fast -> harden
  investigate -> harden
  cantrepro -> harden [label="if reproduced"]
  cantrepro -> next [label="sahjhan defer\ncant-reproduce"]
  defer -> next [label="sahjhan defer\nlow/medium"]
  harden -> blast
  blast -> next
}
```

## Triage Rules

- `test/*`, `doc/*`, `design/*` items → **Fast Path**
- `bug/*` items with determinism = deterministic → **Fast Path**
- `bug/*` items with determinism = intermittent or theoretical → **Investigation Path**
- Any item where the reproduction test unexpectedly passes → **Can't-Reproduce Path**

Commit format: `fix(<scope>): <desc>` with punchlist ID in body.

**Each resolved item gets a `finding_resolved` ledger event — emitted automatically by the `fix_commit` transition** (sahjhan ≥ 0.18.0), so the orchestrator never records it by hand. That event, not the commit or the `state_transition`, is what marks the finding resolved for STATUS/PUNCHLIST and the perspective/pattern/convergence gates. Wherever a path below says "Commit," the orchestrator's follow-up is just: commit → `sahjhan transition fix_commit BH-NNN` (which records both the transition and the resolution). See [phase-fix-loop.md](phase-fix-loop.md) → Per-Item Fix Procedure, Step B.

## Fast Path

For straightforward items where the root cause is obvious from the finding:

1. Write failing test. Verify it fails. Record `test_failed_before_fix`. Minimal fix. Then Per-Fix Hardening below, then [phase-fix-loop.md](phase-fix-loop.md) A.7–A.9 for the commit, the rebase, and the one recorded run.
2. If mutation data exists from step 0e.1, re-run the mutation tool on the changed function(s) and note the before/after mutation kill rate in the commit body (e.g., 'Mutation kill rate: 67% → 92%'). Quality check, not gate.

### Test-only findings

A `test/*` finding says a test is missing or too weak. The code may be right, and then a new test passes. Show that it can fail on a mutant:

1. Write the test, or strengthen the weak one, and run it. If it fails, the code is wrong: record that and go on as in step 1 above, with no mutant.
2. If it passes, copy your worktree and break the copy. The gate refuses the edit in the worktree itself.
   ```bash
   M=$(mktemp -d) && cp -R . "$M" && rm -rf "$M/.git" && echo "$M"
   ```
   In the directory it prints, make one change to the code the test guards, the one the finding says no test would notice. Run the test there. It must fail. If it passes, the test misses what the finding is about: go back to 1.
3. From your worktree, alone on its own Bash line, record the failure and say what you broke:
   ```bash
   sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event test_failed_before_fix --field project=<project> --field run=N --field auditor=holtz --field finding_id=BH-NNN --field test_name=... --field mutant="<file>:<line> <what was changed>"
   ```
4. There is no source to fix. Go on to Per-Fix Hardening, and commit the test.

## Investigation Path

Use extended thinking (ultrathink) for this step — root cause analysis through six abstraction layers requires deep reasoning.

For `bug/*` items where the root cause is not obvious, the bug is intermittent or theoretical, or multiple hypotheses need testing. See [investigation-format.md](investigation-format.md) for the investigation file format.

1. Create the investigation file at `docs/holtz/investigations/{item_id}.md`. That exact path is where `defer_cant_reproduce`'s gate looks for it.
2. **Investigate bottom-up** through the layer stack:

   | Layer | Check |
   |-------|-------|
   | **Data** | Is the input what you think it is? Log actual values, types, shapes at entry point |
   | **Dependencies** | Are called systems working? DB connected, API reachable, file exists, permissions correct? |
   | **State** | Is state correct at each step? Add assertions/logging at intermediate points |
   | **Logic** | Does the code do what it says? Trace actual execution path, not intended one |
   | **Integration** | Do pieces work together? Boundary serialization, type mismatches, contract violations |
   | **Timing** | Race condition, async ordering, cache staleness, concurrency issue? |

   At each layer: form a specific, falsifiable hypothesis. Design the smallest check that confirms or refutes it. Run it. Record in the investigation file.

3. **For regressions:** use `git bisect` to find the breaking commit before investigating layers.
4. **Require HIGH confidence** before fixing. If confidence is LOW or MEDIUM, design one more check to raise it.
5. Once root cause is confirmed at HIGH confidence: write failing test, verify it fails, minimal fix, full suite, commit.
6. Record the root cause and its confidence in the investigation file.

## Can't-Reproduce Path

When the reproduction test passes (bug not triggered), do NOT skip the item. Escalate:

1. **Widen conditions:** Try different inputs, orderings, timing, data sizes, concurrency levels
2. **Check environment:** Different OS, runtime version, dependency versions, config differences
3. **Statistical reproduction:** For intermittent bugs, run the test in a loop (100-1000x) and measure failure rate
4. **Git bisect:** If the behavior "used to work," find the breaking commit
5. **Add instrumentation:** If still not reproducible, add logging/tracing to capture state

Log every attempt in the investigation file. Failed reproduction attempts are evidence.

If not reproducible after structured attempts:

1. Ensure reproduction attempts are documented in `docs/holtz/investigations/{item_id}.md`
2. Run: `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" defer cant-reproduce {item_id}`

The `finding_deferred` event is auto-emitted by the transition — do not record
it by hand. One command, both facts.

Do not silently drop the item.

## Priority Deferral

For LOW and MEDIUM findings where the fix is legitimate but lower priority than the current audit scope. This is not a shortcut — attempt triage before deferring. A finding does not have to be deferred to be left: the hand-over to Step 14 leaves LOW and MEDIUM findings open.

**LOW severity:** All LOW findings may be deferred.

```
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" defer low {item_id}
```

**MEDIUM severity:** Up to half of MEDIUM findings may be deferred. The budget is enforced at deferral time — if the cap is reached, the transition is blocked.

```
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" defer medium {item_id}
```

HIGH and CRITICAL findings are never deferrable via priority (only via can't-reproduce with evidence).

## Per-Fix Hardening

After the fix passes its reproduction test:

1. **Edge variants:** Does the fix handle null, empty, boundary, and concurrent cases? If not, write tests for them.
2. **Regression risk:** Could this specific fix regress? If the fix is in a path without existing test coverage, add a regression test beyond the reproduction test.
3. Do not run the suite here. [phase-fix-loop.md](phase-fix-loop.md) A.9 records it, after the last write to the tree.

This is per-fix robustness, not pattern analysis. Step 11 looks across fixes for systemic issues.

## Blast Radius Analysis

After the fix passes its reproduction test. Order is [phase-fix-loop.md](phase-fix-loop.md) A.5-A.6 blast radius, A.7-A.8 hardening, A.9 recorded suite run.

See [impact-graph-operations.md](impact-graph-operations.md) for the blast radius query commands.

1. **Identify** the changed function(s)/module(s)
2. **Query** the impact graph with `blast_radius` (depth 2, or depth 3 for architectural fixes)
3. **For each node in the blast radius:** check assumptions
4. **Record:** `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event blast_radius --field project=<project> --field run=N --field auditor=holtz --field phase=fix_loop --field step=10 --field finding_id={item_id} --field target_node=<node> --field depth=2 --field affected_count=N` — `fix_commit` gates on it.
