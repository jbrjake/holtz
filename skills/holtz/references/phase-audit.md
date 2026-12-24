# Phase: Audit (Steps 5-8)

> Core rules, rationalization red flags, and quick reference are in [../SKILL.md](../SKILL.md). Read that first if this is a fresh context.

**Check which pass this is.** Run `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" set status perspective`. If any lens is complete, the run is between lenses: go to Step 14 in [phase-fix-loop.md](phase-fix-loop.md) and do nothing on this page.

### Step 5: Dispatch Justine

After Steps 0-4 complete, dispatch Justine as a background subagent to run her own parallel audit. Use the Agent tool with the `justine` agent:
<!-- Justine stays on Opus — her independent synthesis and prediction require full reasoning capability. Do not downgrade. -->

```
Agent(subagent_type="justine", run_in_background=true, prompt="Run a full audit on this codebase. You are being dispatched in parallel with Holtz.

INHERITED RECON: Holtz's recon data is at docs/holtz/recon/ (step0-project-overview.md, step1-toolchain.md, step2-code-signals.md). Read these for context but write your own recon summary and predictions to docs/holtz/justine/recon/ with your own lens ordering and confidence calibration.

Write all output to docs/holtz/justine/ and use docs/holtz/justine/impact-graph.json for your impact graph. Leave docs/holtz/architecture-baseline.md and docs/holtz/LIVING-PUNCHLIST.md untouched. Run through convergence, then stop. Report completion by writing docs/holtz/justine/JUSTINE-SUMMARY.md. Holtz handles the merge and fix loop. This is an autonomous execution context — choose the most conservative default for ambiguities and proceed. Report NEEDS_CONTEXT only if the task is genuinely impossible without human input.")
```

After dispatching, record: `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event justine_dispatched --field project=holtz --field run=N --field auditor=holtz --field mode=full` (or `--field mode=skipped` for targeted audits).

Then run `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition recon_complete` to advance protocol state. The gate refuses once an audit finding is recorded, so run it before recording any.

Continue immediately with Step 6. Justine runs in parallel — that is the point. Check for her results before entering Step 9.

**When reviewing Justine's findings during the merge:** Verify her findings by reading actual code and running actual tests. Justine may have flagged false positives (by design — she prefers false positives over missed bugs). Confirm each finding before it enters the merged worklist. If a finding cannot be reproduced, classify it as Justine-only with a note, not as an Agreement.

### Step 6: Doc-to-Implementation Audit

<HARD-GATE>
Step 6 requires completed recon AND a live impact graph. Verify ALL THREE exist before proceeding:
1. `docs/holtz/recon/step3-recon-summary.md`
2. `docs/holtz/recon/step4-predictions.md`
3. `docs/holtz/impact-graph.json`
If any is missing, STOP and complete Steps 0-4 first. Run `ls docs/holtz/impact-graph.json` to verify — do not assume it exists.
</HARD-GATE>

1. Read project docs, `docs/holtz/recon/step3-recon-summary.md`, and `docs/holtz/recon/step4-predictions.md`
2. Extract testable claims into a checklist file: `docs/holtz/audit/1-doc-claims.md`
3. **README.md is mandatory.** If a README exists, extract every concrete claim into the doc-claims checklist. README claims outrank internal doc claims. Classify each as: VERIFIED, OVERSTATED (code does something weaker), FABRICATED (code doesn't do this — HIGH severity), or UNDERSTATED (code does more).
4. **Prioritize predicted areas first** — process claims matching HIGH-confidence predictions before others, then MEDIUM, then LOW, then unpredicted areas. No audit work is skipped; predictions change the order, not the scope.
5. **For each claim** (or batch of 3-5 related claims): check if a real test exists, record findings via `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event finding` IMMEDIATELY, then move to next batch. When a finding matches a prediction, mark the prediction CONFIRMED in `step4-predictions.md`.
6. **Add semantic edges** (`assumes`, `diverges_from`) per [references/impact-graph-operations.md](references/impact-graph-operations.md). After the step, run `stats` — if edge count did not increase and you processed 5+ claims, STOP and re-examine for missed relationships.
7. Mark unconfirmed predictions as UNCONFIRMED in `step4-predictions.md`.

### Lens Assignment for Steps 7-8

Before dispatching Step 7-8 subagents, determine which lenses each subagent should apply alongside its primary work:

1. Run: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/parse_lens_registry.py --scope per-file --names-only`
2. These per-file lenses will be included in every Step 7-8 subagent brief as a secondary checklist. They are evaluable from a single file read — the subagent checks them as a byproduct of its existing work.
3. Run: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/parse_lens_registry.py --scope cross-file`
4. Cross-file lenses require tracing paths across modules. These get dedicated parallel subagents dispatched at the end of Step 8, using impact graph entry points.

### Step 7: Test Quality Audit

Use **Agent subagents** for this step when possible — each subagent audits a batch of test files and records each finding itself with `sahjhan event finding` as it finds it. Give each one `$CLAUDE_PLUGIN_ROOT`, the run's `project` and `run` values, and its own block of finding IDs (`BH-031`–`BH-045`) that no other subagent is given.

**Model routing:** Dispatch test audit subagents with `model: "sonnet"`. Test quality auditing against a rubric is mechanical pattern-matching work that Sonnet handles well at 5x lower cost. Reserve Opus for the main session where architectural reasoning and cross-referencing happen.

1. Read `docs/holtz/recon/step3-recon-summary.md` for test file locations and `docs/holtz/recon/step4-predictions.md` for predicted areas
2. Partition test files into batches (3-5 files each). **Prioritize predicted areas first.**
3. **Subagent brief.** Instruct each subagent to:
   1. **Read the pattern brief compact. Never `Read` it whole:**
      ```bash
      python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/pattern_brief_compact.py docs/holtz/patterns-brief.md
      ```
      Read one `PAT-NNN`'s full entry from `docs/holtz/patterns-brief.md` only when a pattern match seems likely but uncertain. If a finding matches a pattern ID, reference it in the punchlist item.
   2. Check known patterns against the code being reviewed.
   3. **Apply the per-file lens checklist** — for each test file, also check concerns from all `per-file` scoped lenses (run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/parse_lens_registry.py --scope per-file` for the checklist; focus on each lens's audit priorities as they apply to the file).
   4. Tag all findings with a `**Lens:**` field identifying which lens discovered them.
   5. Record each finding the moment it is found, one per Bash call, with an ID from its block: `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event finding` with the fields in [punchlist-format.md](punchlist-format.md). Before recording one, list what is already recorded (`python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/findings.py list --all`); if another subagent recorded the same defect, report it as a corroboration instead.
   6. Report exactly one status: DONE / DONE_WITH_CONCERNS / BLOCKED / NEEDS_CONTEXT.
   7. Choose the most conservative default for ambiguities — report NEEDS_CONTEXT only if genuinely impossible without human input.

   **When reviewing subagent output:** verify each recorded finding by reading actual code. Subagents may have missed context or misidentified patterns. One that does not hold is deferred as not reproducible in the fix loop ([Can't-Reproduce Path](step-10-fix-loop.md#cant-reproduce-path)).
4. For each batch: audit per [references/anti-patterns.md](references/anti-patterns.md), record findings via `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event finding` IMMEDIATELY after each batch. When a finding matches a prediction, mark the prediction CONFIRMED in `step4-predictions.md`. When mutation data is available from Step 2 (mutation scan), use it as concrete evidence when scoring Rubber Stamp (#11) and Permissive Validator (#12) — a test that passes but doesn't kill mutations for the function it covers is a prime candidate for these anti-patterns.
5. **Add semantic edges** (`tests`, `assumes`, `diverges_from`) per [references/impact-graph-operations.md](references/impact-graph-operations.md). Run `stats` after the step to verify edges were added.
6. Mark unconfirmed predictions for this step as UNCONFIRMED.

If not using subagents: audit one file at a time, write findings before opening the next file.

### Step 8: Adversarial Code Audit

Same subagent strategy, each subagent with its own block of finding IDs. Partition source modules into batches.

**Model routing:** Dispatch source module audit subagents with `model: "sonnet"`. File-level code review against known patterns is a Sonnet-grade task. The main session's adversarial reasoning (testing predictions, confirming bugs) stays on Opus.

1. Read `docs/holtz/recon/step3-recon-summary.md`, `docs/holtz/recon/step2-code-signals.md`, and `docs/holtz/recon/step4-predictions.md`. **Prioritize predicted areas first**, then high-churn files.
2. **Subagent brief.** Instruct each subagent to:
   1. **Read the pattern brief compact. Never `Read` it whole:**
      ```bash
      python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/pattern_brief_compact.py docs/holtz/patterns-brief.md
      ```
      Read one `PAT-NNN`'s full entry from `docs/holtz/patterns-brief.md` only when a pattern match seems likely but uncertain. If a finding matches a pattern ID, reference it in the punchlist item.
   2. Check known patterns against the code being reviewed.
   3. **Apply the per-file lens checklist** — for each source module, also check concerns from all `per-file` scoped lenses (run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/parse_lens_registry.py --scope per-file` for the checklist; focus on each lens's audit priorities as they apply to the file).
   4. Tag all findings with a `**Lens:**` field identifying which lens discovered them.
   5. Record each finding the moment it is found, one per Bash call, with an ID from its block, as in Step 7.
   6. Report exactly one status: DONE / DONE_WITH_CONCERNS / BLOCKED / NEEDS_CONTEXT.
   7. Choose the most conservative default for ambiguities.

   **When reviewing subagent output:** verify each recorded finding by reading actual code. One that does not hold is deferred as not reproducible in the fix loop ([Can't-Reproduce Path](step-10-fix-loop.md#cant-reproduce-path)).
3. For each module batch: review for bugs, write punchlist items IMMEDIATELY. When a finding matches a prediction, mark the prediction CONFIRMED in `step4-predictions.md`. Tag findings with `**Lens:**` field identifying which analytical lens discovered them.
4. **For `bug/*` items:** assess determinism and record in the punchlist item's `**Determinism:**` field. Is this bug deterministic (specific trigger), intermittent (timing/load/ordering dependent), or theoretical (identified from code analysis, not yet observed)? This determines the reproduction strategy in Step 10.
5. **Add semantic edges** (`calls`, `assumes`, `diverges_from`) per [references/impact-graph-operations.md](references/impact-graph-operations.md). Run `stats` after the step to verify edges were added.
5b. **Dispatch cross-file lens subagents.** After source module subagents return, dispatch parallel subagents for cross-file lenses. Run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/parse_lens_registry.py --scope cross-file` to get the list. Group cross-file lenses into 2-3 subagent batches (e.g., batch by relatedness: {integration, contract-adjacent} / {error-propagation, data-flow} / {temporal-protocol, concurrency, semantic-fidelity} / {public-contract}). Each subagent receives:
   - Its assigned lenses with their entry points from the registry
   - The impact graph (`docs/holtz/impact-graph.json`) for edge queries
   - The recon summary for project context
   - Its own block of finding IDs, and instructions to record each finding as Step 7's subagents do and to write the findings for each lens covered to `docs/holtz/audit/lens-{name}.md`
   - The same pattern brief and finding format as other subagents

   **Model routing:** Use `model: "sonnet"` for cross-file lens subagents. Path tracing against entry points is structured work.

   Record: `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event lens_sweep_started --field project=holtz --field run=N --field auditor=holtz --field perspective={lens} --field sweep_type=initial-audit` for each cross-file lens before dispatching.

5c. **Write lens coverage matrix.** After all Step 7-8 subagents (including cross-file) complete, write `docs/holtz/audit/lens-coverage.md`:

   ```markdown
   # Lens Coverage — Initial Audit

   Generated after Steps 7-8. Per-file lenses were checked by every subagent alongside primary work. Cross-file lenses received dedicated subagent sweeps.

   ## Per-File Lenses
   | Lens | Files Covered | Findings | Status |
   |------|--------------|----------|--------|
   | component | all (Steps 7-8) | N | covered |
   | security | all (Steps 7-8) | N | covered |
   | ... | ... | ... | ... |

   ## Cross-File Lenses
   | Lens | Entry Points Traced | Findings | Status |
   |------|-------------------|----------|--------|
   | integration | N edges | N | covered / partial / not-covered |
   | ... | ... | ... | ... |
   ```

   Record: `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event lens_coverage_recorded --field project=holtz --field run=N --field auditor=holtz --field per_file_lenses_covered=N --field cross_file_lenses_covered=N --field artifact_path=docs/holtz/audit/lens-coverage.md`

6. Run `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition audit_complete` to advance protocol state. Mark remaining unconfirmed predictions as UNCONFIRMED in `step4-predictions.md`.

Priority order: error paths, boundaries, state transitions, external integrations, security.
