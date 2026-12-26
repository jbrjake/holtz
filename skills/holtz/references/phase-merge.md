# Phase: Merge (Step 9)

> Core rules, rationalization red flags, and quick reference are in [../SKILL.md](../SKILL.md). Read that first if this is a fresh context.

### Step 9: Merge Justine Findings (Subagent)

Before starting any fix work, check whether Justine has produced results:

1. **Check for Justine's output.** If `docs/holtz/justine/PUNCHLIST.md` exists, Justine has findings to merge.
2. **If Justine is still running** (no `docs/holtz/justine/JUSTINE-SUMMARY.md` and no `docs/holtz/justine/PUNCHLIST.md`), check her output files for stall indicators: no updates in >30 minutes, or 3 consecutive fix iterations with no progress. If stalled, proceed with whatever she has. If she's still actively working, wait — her breadth-first pass is fast.
3. **If Justine has results**, first record the dispatch event (required by the `merge_complete` gate):
   ```
   sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event merge_agent_dispatched --field project=<project> --field run=N --field auditor=holtz
   ```
   Then dispatch the merge agent:

```
Agent(subagent_type="merge-agent", prompt="Merge Justine's punchlist at docs/holtz/justine/PUNCHLIST.md into Holtz's ledger. Follow the merge protocol at ${CLAUDE_PLUGIN_ROOT}/skills/holtz/references/merge-protocol.md: list the pairs at the same place, read them, and run the merge naming the pairs that are the same bug. Archive docs/holtz/justine/ to docs/holtz/archive/justine-{ISO date}/. Return: merged total, agreement count, Holtz-only count, Justine-only count, contradiction count.")
```

4. **After the merge completes:** Read `docs/holtz/MERGE-REPORT.md`. `docs/holtz/PUNCHLIST.md` is your Step 10 worklist. **Check only the contradictions and the pairs graded differently against the code:** the entries under `## Contradictions`, `## Severity Disagreements` and `## Reachability Disagreements`. Read the code each entry is about and add what it shows to the entry. If the grade the merge used is wrong, re-file the id at the right one. Leave a contradiction open.
5. **If no Justine output exists** (she wasn't dispatched or produced nothing), the worklist is unchanged.

Run `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition merge_complete` to advance protocol state.

The punchlist is now built and on disk. **Do not start fixing yet.** `fix_loop_start` routes through `awaiting_clear`, not straight into `fix_loop`: a context reset (`/clear`) is mandatory between building the worklist and the first fix. See [phase-fix-loop.md](phase-fix-loop.md) → the entry HARD-GATE.
