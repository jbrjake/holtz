# Phase: Finalize (Steps 17-20)

> Core rules, rationalization red flags, and quick reference are in [../SKILL.md](../SKILL.md). Read that first if this is a fresh context.

### Step 17: Architecture Baseline Update (Subagent)

Dispatch a subagent in the background to update the architecture baseline:

```
Agent(run_in_background=true, prompt="Update the architecture baseline at docs/holtz/architecture-baseline.md.
Read the format spec at ${CLAUDE_PLUGIN_ROOT}/skills/holtz/references/architecture-baseline-format.md.

1. STRUCTURAL SNAPSHOT: Re-infer the current module dependency graph from code (trace imports/requires across all significant modules). Update the Module Dependencies table, Entry Points list, and Export Surface. Only update what changed — do not rewrite unchanged sections.

2. DOCUMENTED INTENT: Read current project docs (CLAUDE.md, README, ARCHITECTURE.md if they exist). Compare against the Documented Intent section of the baseline. If documented rules changed, update Layering Rules, Boundaries, Conventions, and Invariants to match. Note any changes.

Do NOT modify the Drift Log — it was already updated during Step 0.

Write changes to docs/holtz/architecture-baseline.md. Report what sections changed and why.")
```

After the subagent completes, record the event (required by the `finalize` gate):
```
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event baseline_updated --field project=<project> --field run=N \
  --field auditor=holtz --field sections_changed="<comma-separated list of changed sections>"
```

### Step 18: Pattern Library Contribution (Subagent)

Read [pattern-contribution-protocol.md](pattern-contribution-protocol.md) and follow sections 1-4: discover new patterns from `docs/holtz/patterns-brief.md`, generalize, PII-scrub, and stage the files in `docs/holtz/pattern-submissions/`. Submit nothing and ask the user nothing. Record `staged`, or `no_new_patterns` if there were none:
```
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event pattern_contribution_complete --field project=<project> --field run=N --field auditor=holtz --field patterns_submitted=0 --field outcome=<staged|no_new_patterns>
```

### Step 19: Living Punchlist Update (Subagent)

Update `docs/holtz/LIVING-PUNCHLIST.md` (or create it on first run — see [references/living-punchlist-format.md](references/living-punchlist-format.md)):

1. Refresh Risk Hotspots: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/findings.py audited-files --min-runs 2`
2. Add new patterns from this run's pattern brief
3. Update Architectural Risks from drift log (MEDIUM+ severity entries)
4. Derive new proactive checks from patterns, hotspots, and drift
5. Move cooled hotspots (no finding names it in two consecutive converged runs) to History with note
6. Append run summary to History section

After the subagent completes, record the event (required by the `finalize` gate):
```
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event living_punchlist_updated --field project=<project> --field run=N \
  --field auditor=holtz --field patterns_added=<count> --field hotspots_updated=<count>
```

### Step 20: Finalize

This is the LAST step — nothing comes after it.

Run `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition finalize` — this transitions to the terminal `finalized` state. The finalize gate verifies: architecture baseline updated (Step 17), living punchlist updated (Step 19), new patterns staged or none found (Step 18).

After finalization, the daemon is stopped automatically by the `stop_hook.py` and `protocol_tracker.py` hooks when the state reaches `finalized`. No manual `daemon stop` command is needed.

**Last thing you say to the user:** tell them to type `holtz-stop`. Until they do, every session in the project stays sandboxed, where `git`, `docker` and some CLIs behave oddly. If Step 18 recorded `staged`, name the pattern files first. Say it once:

> New bug patterns are staged in `docs/holtz/pattern-submissions/`: {file names}. To offer them to the Holtz pattern library, type `holtz-stop`, then ask me to submit them. `PR-BODY.md` there says how to do it by hand.
>
> Audit complete. Type `holtz-stop` to unsandbox this project.

Do not try to lift the sandbox yourself. There is no agent-reachable switch.
