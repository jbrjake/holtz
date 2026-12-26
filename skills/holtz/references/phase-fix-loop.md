# Phase: Fix Loop (Steps 10-14)

> Core rules, rationalization red flags, and quick reference are in [../SKILL.md](../SKILL.md). Read that first if this is a fresh context.

<HARD-GATE>
Before entering the fix loop, read [references/step-10-fix-loop.md](references/step-10-fix-loop.md) and record:
`sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event reference_read --field project=<project> --field run=N --field auditor=holtz --field path=step-10-fix-loop.md`
The `fix_loop_start` transition will not pass without this event.
</HARD-GATE>

<HARD-GATE>
**A context reset is mandatory between building the punchlist and the first fix.** `fix_loop_start` does **not** land you in `fix_loop` — it lands in `awaiting_clear`. The punchlist is now complete on disk; auditing it and fixing it are separate contexts. So:

1. Run `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition fix_loop_start` → you are now in `awaiting_clear`.
2. Tell the user to `/clear`. The turn stops; the daemon survives (it holds the session key). This is a context reset, **not** a stopping point — the run resumes after the clear.
3. After `/clear`, Claude Code fires a `SessionStart` that records the `context_reset` event, and the primer re-injects state on your next turn. **Re-read [references/step-10-fix-loop.md](references/step-10-fix-loop.md)** (your context was wiped), `docs/holtz/HANDOFF.md` and the worklist from disk. [window-handoff.md](window-handoff.md) says what the handoff holds.
4. Run `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition resume` → now you are in `fix_loop`.

The `resume` gate requires a `context_reset` whose provenance is a real reset — `/clear`, a compaction, or a brand-new session. Nothing else can write one: it is not produced by sending a message, and a `--resume`/`--continue`/`/branch` session does not count, because those carry the old context forward. Talking your way past this gate is not available; the only way through is an actual reset (#79).

The same `awaiting_clear` boundary recurs mid-loop via `iteration_boundary` (Step 12), and once per lens after the first (Step 14). Entering fixes and resuming fixes use identical machinery.
</HARD-GATE>

### Step 10: TDD Fix Loop

Read [references/impact-graph-operations.md](references/impact-graph-operations.md) for blast radius queries.

**Re-read worklist.** Query it; do not read `docs/holtz/PUNCHLIST.md`. The fix loop works `user_reachable` findings only — `fix_commit` refuses the rest:
```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/findings.py list --reachability user_reachable
```

A `fault_injected` finding is hardened in one commit per module at Step 15; a `theoretical` one is auto-deferred when it is filed. To move a `fault_injected` finding onto the workable list, run a reachability probe and re-file it with `--field reachability=user_reachable` — the latest filing decides. A deferred id stays deferred: when a probe finds a path to a `theoretical` one, file the defect as a new finding at `user_reachable`. Do neither without a probe that found a path.

**Hand over to [Step 14](#step-14-lens-rotation) when no CRITICAL and no `user_reachable` HIGH is open.** Check before every dispatch:
```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/findings.py list --severity CRITICAL --count
python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/findings.py list --severity HIGH --reachability user_reachable --count
```
When both print 0, dispatch no more fixes, merge the subagents still in flight, and go to Step 14. Leave the MEDIUM and LOW findings open. They stay on the punchlist to the end of the run; defer them only when a gate asks for it.

A `fault_injected` CRITICAL counts, and `fix_commit` refuses it. Harden its module now, as item 3 of Step 15 in [phase-convergence.md](phase-convergence.md) says.

#### Per-Item Fix Procedure (MANDATORY — do not skip steps)

Fixes are **delegated to subagents; the orchestrator merges and records.** You (the orchestrator) do not read a finding's code or author its test and fix in your own context — that is the subagent's job, and it is what keeps the main context under the ~300K budget (see SKILL.md → Context Survival Protocol). Each subagent does the **whole TDD cycle in its own enforced worktree** — writing the failing test, recording it, writing the fix, running the suite, committing. You keep the **merges and the protocol-state transitions**; those stay linear in one place.

**The subagent is under the same enforcement you are.** The hooks fire on a subagent's Bash/Edit exactly as they fire on yours, and the TDD gate is scoped to the caller: the pre-edit hook stops a subagent from writing a source fix until **that subagent** has recorded `test_failed_before_fix` since the last transition, and a sibling's does not count. Its `sahjhan event ...` calls write the same ledger you read. "Follow TDD" is not a request you make of the subagent in its prompt — it is mechanically unavoidable for it, just as it is for you. (This is why the subagent must run Sahjhan, not avoid it: recording the TDD events is exactly what unblocks its own edits.)

**Redesign instead of patching again.** Before each dispatch, list the fix commits that caused two or more open findings:
```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/findings.py by-cause
```
Findings caused by the same fix commit go to **one** subagent, ahead of the rest of the punchlist. Give it the whole group, the commit, and the instruction to replace what that commit built rather than patch it. Run step 12 once per id.

Take the other findings in punchlist order, up to three subagents in flight:

**Step A — Dispatch the fix subagents (investigate + author + verify, each in its own worktree).**
Launch up to **3** Agent subagents at once, one finding or one group each, with `isolation: "worktree"`. Give each: the finding (ID, description, location, category, Discovery Chain), which triage path it falls under (see [references/step-10-fix-loop.md](references/step-10-fix-loop.md)), the instruction to work **only** what it was given, the name of the branch you merge onto (`git rev-parse --abbrev-ref HEAD`), the project's name, the run number, and `$CLAUDE_PLUGIN_ROOT` so it can invoke Sahjhan.

**Model routing:** `model: "sonnet"` for a test that can't fail, or a fix confined to one file. Everything else → `model: "opus"`.

Tell it: "Read `${CLAUDE_PLUGIN_ROOT}/skills/holtz/references/fixer-brief.md` and follow it." The [brief](fixer-brief.md) takes it from step 0, putting its worktree on your branch, to step 10, recording the suite. Do not restate its steps in the prompt.

The subagent returns a **compact result**, not artifacts to apply: root cause + confidence (`bug/*` needs HIGH confidence before any fix), the blast-radius node, the test name(s), the suite pass-count, and its worktree's branch. The edits, the commit and the ledger events are already on disk — that is the whole point. The subagent runs **no** `transition`; those are yours. Its one exception is the pending-commit block: a subagent whose `git commit` is refused for an unregistered earlier commit registers that commit itself, from its own worktree, with `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition fix_commit BH-NNN`.

If the subagent cannot reach HIGH confidence, it records nothing, leaves the tree clean, and returns its investigation notes plus a recommendation (defer-low / defer-medium / can't-reproduce with evidence). You then follow the deferral path in [references/step-10-fix-loop.md](references/step-10-fix-loop.md) — do not invent a fix.

**Step B — Orchestrator merges and records.** You author and apply nothing. Take finished subagents **one at a time**, in the order they finish:

11. **Merge, then validate — read the evidence, don't redo it.** `git merge --ff-only <worktree-branch>`.

    A refusal means the subagent's rebase is stale. Send it back to its worktree for this rework path, and retry the merge when it returns:
    - **Rebase again** — the brief's step 9 rebase, onto the branch as it stands now; no second commit. A conflict ends as the brief's step 9 says.
    - **Then record again** — the brief's step 10, alone on its own Bash line.
    - **Then return** its compact result.

    Then `python3 ${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/verify_suite.py --check --scope affected` exits 0 only if a `suite_green` names *this exact tree*, and the ledger must show this finding's `test_failed_before_fix` and `hardening_complete` (`sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" status`).
    - `--check` prints `no suite_green for this working tree`: send the subagent back to record again (the brief's step 10), then retry this step.
    - Either event missing from the ledger, or a record that comes back red: the fix is not real. Send it back or defer; do not record it.

12. `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition fix_commit BH-NNN` — the item id is **positional** (`item_id=BH-NNN` also works); the CLI rejects `--item-id`. Its suite gate re-reads the same `suite_green` step 11 did: the tree hash names content, and a fast-forward merge does not change content, so no second run is needed. **This transition auto-records the `finding_resolved` event for BH-NNN** (id from the arg, commit hash from `HEAD`, run context inherited from the ledger). That resolution event — not the transition itself — is what marks the finding resolved for STATUS.md / PUNCHLIST.md "Resolved" counts and every downstream gate (`pattern_check`, `set complete perspective`, `converge`). You do **not** record `finding_resolved` by hand; one command does both. (Emitted by sahjhan ≥ 0.18.0; the pin is enforced by `scripts/check_sahjhan_pin.py`.)
13. Move to the next finished subagent.

Merge and record **one subagent at a time** — the ledger is a single hash chain, so the transitions stay linear. The subagents run concurrently: each holds its own worktree, so its tree hash is its own, and each is gated by the **same** TDD pre-edit hook you are, keyed on the actor that recorded the failing test. A subagent cannot write its fix before recording `test_failed_before_fix`, and a sibling's failing test does not authorise it. Its `suite_green` is bound to a tree hash rather than to its word — that pair is what lets you merge on a ledger read instead of a second suite run.

#### Fix Loop Output Rules

**During the fix loop, do not write explanatory text between fixes.**
Your output should be:
- Tool calls (test writes, edits, bash commands)
- One-line status after each fix_commit: "FIX N/M: BH-NNN resolved. Suite: X pass."
- Nothing else until the hand-over to Step 14.

If you find yourself writing a summary table, STOP. You are not in the finalize phase.

### Step 11: Pattern Analysis [recurring: every 3-5 fixes during Step 10, through round 8]

After round 8, skip this step.

Use extended thinking (ultrathink) for this step — cross-finding pattern discovery and sibling search require deep reasoning.

Two ways to run it:

- **Stay in `fix_loop`** (usual). Do steps 1-5. Step 5 satisfies the `iteration_boundary` gate.
- **Enter `pattern_analysis`**, when `iteration_boundary` blocks you and names `pattern_check`. Run `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition pattern_check`, do steps 1-5, then `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition pattern_done`, gated on step 5.

When `pattern_done` reports amplification, run this, then `pattern_done` again:

```bash
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" defer batch --severity low,medium
```

1. **Read every finding, open and closed:**
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/findings.py list --all
   ```
   Use `findings.py show BH-NNN` for a finding's full record.
2. Group resolved items by category. Also compare Discovery Chains across items — items in different categories but with similar chains may share a root cause. For groups of 2+: identify the pattern, search for siblings, record each sibling IMMEDIATELY — one call per sibling, before the next group:

   ```bash
   sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event finding \
     --field project=<project> --field run=N --field auditor=holtz \
     --field phase=fix_loop --field step=12 \
     --field id=BH-NNN --field severity=HIGH --field category=bug/logic \
     --field location="file.py:1" --field perspective=component \
     --field reachability=user_reachable --field description="..." \
     --field pattern_id=PAT-NNN
   ```

   `pattern_id` is what charges the sibling to this round — an untagged sibling is invisible to the round cap. At most 3 of a round's siblings may still be open when the round ends. Merge a sibling that repeats a finding already on the board — `BH-MMM` is that finding, still open and at least as severe as `BH-NNN`:

   ```bash
   sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition merge_finding BH-NNN BH-MMM
   ```

   When `BH-MMM` is already resolved or deferred, close `BH-NNN` through `defer cant-reproduce` and its investigation file (Step 10). When `BH-MMM` deserves the higher grade, re-file it at that severity first — severity is the latest filing.

   `iteration_boundary` also requires the run to have closed or merged at least as many findings as the round opened. Past 25 open findings carrying a `pattern_id`, no round is owed until they are closed.
3. **Update impact graph:** Add `shares_pattern` edges between all instances of the same pattern (e.g., if BH-003 and BH-007 are both PAT-001 instances, link the functions they involve with `shares_pattern` edges including the pattern ID in the note).
4. **Read the pattern brief compact. Never `Read` it whole:**
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/pattern_brief_compact.py docs/holtz/patterns-brief.md
   ```
   Read one `PAT-NNN`'s full entry from `docs/holtz/patterns-brief.md` only when updating that entry.
5. **Update `docs/holtz/patterns-brief.md`.** Append each new pattern in this format:

   ```markdown
   ## PAT-{NNN}: {name} (Run {R}, {date})
   **What to look for:** {1-2 sentences: the specific code shape or practice that indicates this bug class}
   **Detection heuristic:** {grep pattern, structural check, or question to ask about the code}
   **Example:** {one concrete instance from a prior finding, anonymized to the pattern level}
   ```

   If the file does not exist, create it with this header:

   ```markdown
   # Holtz Pattern Brief

   > Read this before starting any audit work. These patterns were discovered
   > in prior audits of this project. Check for them in the code you're reviewing.
   ```

   **Deduplication:** Before appending, check if the new pattern is a refinement of an existing entry (same bug class, similar detection heuristic). If so, update the existing entry with improved heuristics or examples rather than adding a duplicate.

   **Rolling policy:** The brief is capped at 20 active entries and 40 KB. When a new pattern would push the count past 20, move the 5 oldest entries (by discovery date) in a single batch to `docs/holtz/patterns-brief-archive.md`. The archive uses the same format but is not read by subagents by default. If the archive file does not exist, create it with the same header but titled `# Holtz Pattern Brief — Archive`. Compress every entry over 2 KB to the four lines above and move what does not fit to `docs/holtz/pattern-round-NN.md`, NN being this round's number, linked from the entry's **Example:** line. Step 4's compact read names the entries and briefs that are over.

6. **Record the round.** After step 5, alone on its own Bash line — chaining records nothing:
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/pattern_round.py --record --siblings-found M
   ```
   `patterns_found` is counted from the brief's `## PAT-NNN:` headings; an entry appended after this waits for the next round.

### Step 12: Per-Fix Hardening [recurring: after each fix in Step 10]

After each fix: edge case variants (null, empty, boundary, concurrent), regression tests for similar code paths.

### Step 13: Blast Radius Check [recurring: after each fix in Step 10]

After each fix: impact graph 2-hop query. Check downstream assumptions. If an assumption is violated, create a new punchlist item.

### Step 14: Lens Rotation

Read [references/lens-registry.md](references/lens-registry.md) for the full set of analytical lenses. The convergence loop rotates through lenses. True convergence requires ALL lenses clean in the same final sweep.

Step 10 hands over here. The first lens is swept in `fix_loop`, straight away and with no reset. After a `/clear`, `docs/holtz/HANDOFF.md` names the last sweep started: finish that lens if it is not complete, and otherwise take the next one it names.

**Determine sweep strategy per lens.** Run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/parse_lens_registry.py` and read `docs/holtz/audit/lens-coverage.md` (written after Steps 7-8). The sweep strategy depends on lens scope and initial audit coverage:

| Scope | Initial Coverage | Sweep Strategy |
|-------|-----------------|----------------|
| per-file | covered | **Gap-fill:** Audit only files not covered in initial audit (new files, files changed by fixes, files missed by subagent batching). Record `sweep_type=gap-fill`. |
| per-file | not covered | **Full:** Standard Steps 6-8 scoped to this lens. Record `sweep_type=full`. |
| cross-file | covered | **Focused:** Re-trace entry points from lens registry using updated impact graph. Focus on paths affected by fixes since initial audit. Record `sweep_type=cross-file-focused`. |
| cross-file | not covered | **Full:** Standard Steps 6-8 scoped to this lens entry point. Record `sweep_type=full`. |

For each lens sweep, record: `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event lens_sweep_started --field project=<project> --field run=N --field auditor=holtz --field perspective={lens} --field sweep_type={type}`

**Sweep brief.** Dispatch every sweep, first and second, to a subagent of its own, one lens each. Put this in its prompt with `<lens>` filled in:

```
Open source files with the Read tool, five times or more. Files read with sed, cat or grep do not count.
Write what you checked and what you found to docs/holtz/audit/lens-<lens>.md, even when you found nothing.
In that file, under the heading "## Proposed Edges", list the links you saw between functions, one a line, each end written path/to/file.py::name:
<from>|<to>|<type>|<note>
The types are tests (from the test to the code), calls, assumes and diverges_from. Then add them to the impact graph, and correct any it skips:
python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/impact_graph.py apply_edges docs/holtz/audit/lens-<lens>.md
End with a report that names the functions and classes you checked. Its first line is:
LENS: <lens>
You are then asked up to five questions about the code. End with the report again, its first line now giving one letter for each question, in order:
LENS: <lens> ANSWERS: A,B,C,D,A
When you are blocked, the message says what is missing. Do it, then end the same way.
```

**Gap-fill sweep procedure (per-file lenses with initial coverage):**
1. Read `docs/holtz/audit/lens-coverage.md` for which files were covered
2. Identify gaps: files created/modified since initial audit (`git diff --name-only` from audit commit), plus any files not in subagent batches
3. Dispatch a subagent with the sweep brief, the gap files and the lens's audit priorities
4. Write findings to `docs/holtz/audit/lens-{name}.md`

**Focused sweep procedure (cross-file lenses with initial coverage):**
1. Read the lens's initial audit output at `docs/holtz/audit/lens-{name}.md`
2. Query impact graph for edges relevant to this lens's entry point
3. Focus on paths that include nodes modified by fixes since the initial audit
4. Dispatch a subagent with the sweep brief, the focused path list and lens audit priorities
5. Write findings to `docs/holtz/audit/lens-{name}.md` (append or replace)

A sweep run in `audit` — every lens after the first — reaches the fix loop through a context reset:

```bash
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition fix_loop_start
```

Tell the user to `/clear`, and stop. After the clear:

```bash
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition resume
```

Fix the sweep's findings in Step 10. Once no CRITICAL and no `user_reachable` HIGH is open under this lens and the full suite is green, record the iteration:

```bash
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event iteration_complete --field project=<project> --field run=N --field auditor=holtz --field phase=fix_loop --field step=14 --field perspective={lens} --field items_resolved={resolved} --field items_remaining={remaining} --field test_count={tests} --field tests_passed=true
```

`set complete perspective` needs two iterations for the lens, each after a sweep of its own. After the first, record `lens_sweep_started` again, sweep the lens over what the fixes changed, fix what it finds to the same line, and record the second.

A lens passes clean when every CRITICAL and every `user_reachable` HIGH **filed under that lens** is resolved or deferred — findings under other lenses do not block it, and neither does a `fault_injected` HIGH under this one. Then complete it:

```bash
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" set complete perspective <name>
```

A refusal names each gate that is not met. Meet it and run the command again. When it succeeds the run is in `perspective_clean`:

- **Lenses remain** (`sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" set status perspective`): rotate, naming the lens you just completed. The run is in `audit`; sweep the next lens there, from the top of this step.
  ```bash
  sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition lens_rotate <name>
  ```
- **All 13 are complete:** go to Step 15 in [phase-convergence.md](phase-convergence.md).

To see one lens's board: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/findings.py list --lens <name>`.

**Three transitions need a `full` green first** — `iteration_boundary`, `set complete perspective`, `converge`. Run `python3 ${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/verify_suite.py --record --scope full` before each. This is the periodic whole-suite run that re-bases what `--scope affected` measures against; per-fix greens never satisfy it.

**Circuit Breakers:**
- **MAX_ITERATIONS:** 15 fixes **per iteration window**. Enforced by Sahjhan's `fix_commit` circuit-breaker gate, which counts `fix_commit`s *since the last `iteration_boundary`* — so the cap resets at each `/clear`. If a single uncleared window hits 15, run `iteration_boundary` + `/clear` to continue (or report remaining items). Whole-run convergence is **not** capped: a long audit fixes >15 findings across multiple windows (fixed in #67; a prior lifetime cap made >15-finding audits unconvergeable).
- **SAME_ITEM:** 3 attempts on the same punchlist item. After 3, escalate to the user.
- **NO_PROGRESS:** 3 consecutive iterations that close no finding and complete no lens. Stop and report.
- **CONTEXT_BUDGET:** As the context nears ~300K tokens (SKILL.md, Context Survival Protocol), wrap up the current item and proceed to the convergence boundary — run `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition iteration_boundary` and instruct `/clear`. Do not wait for compaction.

**Answering the user mid-loop (#69).** If the user asks you something that genuinely needs the turn handed back, run `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition pause` first. It moves `fix_loop -> awaiting_human`, which is the one non-terminal state the Stop hook lets you stop in — and unlike `holtz-stop` it keeps the daemon and the session key alive, so `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition resume` picks the run straight back up. There is no gate on either direction; pausing to talk to a human is always legitimate.

This is **not** a licence to ask whether to continue. Continuing is the default (see SKILL.md's Autonomy section) — `pause` is for a question the user actually asked, not for converting a blocked gate into "how would you like me to proceed?"

**Test / lint for non-standard targets.** `verify_suite.py` runs the suite as `<python> -m pytest -x --ff --tb=short -q`, without the tests recon recorded as `test_excluded`, and picks `<python>` itself: an in-tree venv (`.venv/` or `venv/` with a `pyvenv.cfg` — uv, virtualenv, in-project poetry), else `$HOLTZ_PYTHON`, else `python3`. The perspective-completion and `converge` gates run the linter directly, resolved via the `PATH` of the shell you invoke them from. If the target's interpreter lives outside the tree (conda, poetry's cache), or its linter needs a wrapper, export these **once at run start**:

```bash
export HOLTZ_PYTHON=/path/to/env/bin/python   # a real interpreter, not a shim script
export HOLTZ_LINT='.venv/bin/ruff check .'    # or: poetry run ruff check .
```

The scripts under `enforcement/scripts/` are launched with `python3` and no wrapper, exactly as written above — they need no project environment of their own. When a gate command fails, Sahjhan surfaces a tail of its stderr in the block reason (sahjhan ≥ 0.16.0, holtz #63).

```dot
digraph {
  rankdir=TB
  node [shape=box]

  recover [label="sahjhan status\n+ findings.py list"]
  handover [label="Open CRITICAL or\nreachable HIGH?" shape=diamond]
  fix_loop [label="Step 10 (next batch)\n→ Step 11 (every 3-5)\n→ suite green + linters"]
  breaker [label="Circuit breaker\ntripped?" shape=diamond]
  escape [label="Take the escape it names\n(/clear, defer batch, merge)\nor report to user"]
  swept [label="Step 14: current lens.\nSweep fixed? Record\niteration_complete.\nTwo recorded?" shape=diamond]
  lens_clean [label="Current lens:\nCRITICALs fixed AND\nreachable HIGHs closed AND\nquiz passed + suite green?" shape=diamond]
  mark [label="sahjhan set complete\nperspective <lens>"]
  scope_check [label="Lens scope?\n(parse_lens_registry.py)" shape=diamond]
  gap_fill [label="Gap-fill sweep:\nper-file lens,\ncovered areas only"]
  focused [label="Focused sweep:\ncross-file lens,\naffected paths only"]
  full_sweep [label="Full sweep:\nSteps 6-8 scoped\nto lens"]
  coverage [label="Initial audit\ncoverage?" shape=diamond]
  swept_in [label="Swept in audit?" shape=diamond]
  all_done [label="All 13 lenses\ncomplete?" shape=diamond]
  harden [label="Step 15: harden fault-injected\nfindings, one commit\nper module"]
  final [label="Step 16 resweep:\nevery lens at once, over\nwhat the run changed (+2 hops)"]
  clean [label="New CRITICAL or\nreachable HIGH?" shape=diamond]
  gate [label="converge gate:\nCRITICALs fixed, reachable\nHIGHs closed, not diverging?" shape=diamond]
  converged [label="CONVERGED\n(MEDIUM/LOW may\nstill be open)"]
  back [label="sweep_dirty:\nback to the fix loop"]
  boundary [label="sahjhan transition\niteration_boundary\nTell user: /clear\nSTOP" shape=octagon style=bold]
  to_fixes [label="sahjhan transition\nfix_loop_start\nTell user: /clear\nSTOP" shape=octagon style=bold]

  recover -> handover
  handover -> fix_loop [label="yes"]
  handover -> swept [label="no"]
  fix_loop -> breaker
  breaker -> escape [label="yes"]
  breaker -> handover [label="no"]
  escape -> boundary [label="/clear"]
  escape -> recover [style=dashed label="defer batch,\nmerge"]
  swept -> scope_check [label="no\n(sweep it)"]
  swept -> lens_clean [label="yes"]
  lens_clean -> mark [label="yes"]
  lens_clean -> scope_check [label="quiz not passed\n(sweep it again)"]
  lens_clean -> fix_loop [label="suite or\nlinter red"]
  mark -> all_done
  all_done -> scope_check [label="no\n(lens_rotate <lens>,\nthen sweep in audit)"]
  scope_check -> coverage [label="per-file"]
  scope_check -> coverage [label="cross-file"]
  coverage -> gap_fill [label="per-file\ncovered"]
  coverage -> focused [label="cross-file\ncovered"]
  coverage -> full_sweep [label="not covered"]
  gap_fill -> swept_in
  focused -> swept_in
  full_sweep -> swept_in
  swept_in -> to_fixes [label="yes"]
  swept_in -> handover [label="no\n(in fix_loop)"]
  all_done -> harden [label="yes"]
  harden -> final
  final -> clean
  clean -> back [label="yes"]
  clean -> gate [label="no"]
  gate -> converged [label="yes"]
  gate -> back [label="no"]
  back -> fix_loop
  boundary -> recover [style=dashed label="/clear + resume"]
  to_fixes -> recover [style=dashed label="/clear + resume"]
}
```
