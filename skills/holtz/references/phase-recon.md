# Phase: Recon (Steps 0-4)

> Core rules, rationalization red flags, and quick reference are in [../SKILL.md](../SKILL.md). Read that first if this is a fresh context.

## Steps (run in order, do not skip)

### Step 0: Project Overview + Drift Detection

#### Confirm the boundary (before anything else)

```bash
python3 "$CLAUDE_PLUGIN_ROOT/skills/holtz/scripts/boundary_check.py"
```

**If it does not print `BOUNDARY: confined`, stop.** Tell the user to type `holtz-start` — the bare word, on its own line, in the normal input box — and wait. Only they can do it, and the audit cannot proceed without it: the daemon refuses to serve until it can confirm the boundary is up.

It sandboxes your shell away from the daemon socket that holds the quiz answers. Hooks run outside the sandbox, so enforcement still works.

#### Run Initialization

Determine the run number N (check `docs/holtz/runs/` for existing runs, or start at 1). `<project>` in the commands below is the name of the audited project's folder. Then set up the run ledger and protocol state — **both commands must succeed before any events are recorded:**

> **`--config-dir` is required** when running as an installed plugin. The enforcement config lives in the plugin cache at `$CLAUDE_PLUGIN_ROOT/enforcement`, not in the target project. All sahjhan commands must include `--config-dir "$CLAUDE_PLUGIN_ROOT/enforcement"`. Without it, sahjhan looks for `enforcement/` relative to CWD (the target project) and fails.

```bash
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" ledger create --from run N --activate
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition run_start
```

> **Warning:** Skipping `sahjhan ledger create --from run N --activate` causes "no ledger found for template 'run'; using default ledger" warnings on every subsequent `sahjhan render` and `sahjhan transition` (~20+ times per audit). Always create and activate the ledger before `run_start`.

The `--activate` flag sets the active-ledger marker so all subsequent sahjhan commands automatically target this run's ledger. No `--ledger run-N` needed on individual commands.

**If the daemon dies mid-run, the audit is over.** Report it, name `/tmp/sahjhan-daemon.log` as where the crash output is, and stop. Starting a fresh run is the user's call: they type `holtz-start` to arm for it.

#### Reference Reader Subagent

Before starting recon steps, dispatch a reference reader subagent to pre-digest consumable reference docs. This keeps full doc content out of the main context.

```
Agent(subagent_type="general-purpose", model="sonnet", prompt="
Read the following reference docs and return a structured brief for each.
Return ONLY the brief — do not include the full doc text.

For each doc, extract:
1. The key rules/requirements (numbered list, 1-2 sentences each)
2. Any format templates or required fields
3. Any decision criteria or thresholds

Docs to read:
- skills/holtz/references/recommendation-escalation.md
- skills/holtz/references/punchlist-format.md
- skills/holtz/references/status-file-format.md
- skills/holtz/references/recon-procedures.md
- skills/holtz/references/architecture-baseline-format.md
- skills/holtz/references/living-punchlist-format.md
- skills/holtz/references/investigation-format.md
- skills/holtz/references/merge-examples.md
- skills/holtz/references/pattern-contribution-protocol.md

Format your response as:
## <doc-name>
<extracted brief>
(Full protocol: `<path>` — re-read only if the brief is insufficient.)
")
```

Use the returned brief as your working reference for Step 0. Do NOT read the full docs in the main session unless the brief is insufficient for a specific decision.

**Keep in main context** (do NOT move to the reader subagent):
- `references/anti-patterns.md` — cross-referenced during Step 7
- `references/lens-registry.md` — cross-referenced throughout
- `references/merge-protocol.md` — cross-referenced during Step 9
- `references/impact-graph-operations.md` — cross-referenced throughout for graph CLI commands
- `references/output-format.md` — cross-referenced for terminal output throughout
- `references/step-10-fix-loop.md` — cross-referenced during Step 10

Use the reference reader brief for recon procedures (Steps 0-4, mutation scanning, pattern library, architecture drift, predictive recon). If the brief is insufficient for a specific step, re-read [references/recon-procedures.md](references/recon-procedures.md) directly.

Read [references/impact-graph-operations.md](references/impact-graph-operations.md) for all graph CLI commands (initialization, reconciliation, edge operations, blast radius).

Create `docs/holtz/` and `docs/holtz/recon/`. Read project structure, docs, CLAUDE.md, architecture. Initialize or reconcile the impact graph. Run architecture drift detection.

Output: `docs/holtz/recon/step0-project-overview.md`

**After each step:** record a `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event recon_step` with the step number and artifact path. Additionally, record significant findings as `recon_finding` events (e.g., `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event recon_finding --field project=<project> --field run=N --field auditor=holtz --field phase=recon --field step=N --field topic=architecture --field content="..."`) so they are captured in the ledger alongside the markdown artifacts.

### Step 1: Run Toolchain (Subagent)

Dispatch a subagent to run in parallel:
- Identify test framework, runner, build system
- Run test suite (capture pass/fail/skip/coverage)
- Check CI pipeline status (if CI exists)
- Run linters/type checkers if configured

Output: `docs/holtz/recon/step1-toolchain.md`

**The linter and the interpreter the gates use:** record them once the subagent reports.

```bash
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event toolchain_recorded --field project=<project> --field run=N --field auditor=holtz --field lint="python3 -m flake8 --max-line-length 99 tqdm tests" --field python=python3
```

- `lint`: the command the subagent linted with, as it ran from the project root (`.venv/bin/ruff check .`, `poetry run ruff check .`). `none` if the project has no linter. Each lens and `converge` need it to exit 0.
- `python`: `python3`, or the absolute path of the interpreter that has the project's packages if it is outside the tree (conda, poetry's cache). Name a real interpreter, not a shim script. An in-tree `.venv/` or `venv/` is used without being named.

`recon_complete` tries both. It refuses a lint command that does not start or takes over 30 seconds, and an interpreter path that does not run pytest. Lint errors do not stop it. To correct either, record both again.

**A test that cannot run in this environment** (it needs a network, or a semaphore the sandbox denies): record it now, one command per test. Suite runs leave it out, and STATUS.md lists it.

```bash
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event test_excluded --field project=<project> --field run=N --field auditor=holtz --field test_id="tests/test_pool.py::test_workers" --field reason="needs a semaphore the sandbox denies"
```

Both events count only when recorded during recon. After it, skip a test in the project's own files.

### Step 2: Code Signals (Subagent)

Dispatch a subagent to run in parallel:
- Git churn analysis (top 20 most-changed files in last 50 commits)
- Mutation scan (optional — auto-detected)
- Find skipped/disabled tests
- Cold file coverage scan: list all source files, then list the files every run's findings have named:
  ```bash
  python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/findings.py audited-files
  ```
  A file counts as "audited" if that listing names it; the rest are cold, and on a first run the listing is empty. Compute `cold_file_ratio = files_never_audited / total_source_files`. Write inventory to `docs/holtz/recon/step2-cold-files.md`.

Output: `docs/holtz/recon/step2-code-signals.md`

### Step 3: Recon Summary

Synthesize Steps 0-2 into mental model. Load pattern library. Run recommendation escalation per [references/recommendation-escalation.md](references/recommendation-escalation.md).

Output: `docs/holtz/recon/step3-recon-summary.md`

### Step 4: Predictions

Use extended thinking (ultrathink). Rank where bugs are likely to be found using six input sources: pattern brief, impact graph edges, git churn, prior run findings, recon observations, and cold file inventory. When `cold_file_ratio` exceeds 40%, add at least 3 cold files to predictions as MEDIUM-confidence targets with basis "never audited — unknown risk," prioritizing files closest to entry points or with the most inbound impact graph edges. Each prediction includes: Target, Predicted Issue, Confidence (HIGH/MEDIUM/LOW), Basis, Lens, Graph Support, Outcome.

Output: `docs/holtz/recon/step4-predictions.md`

### Step 5: Lens Quiz Bank Generation (must complete before `recon_complete`)

The lens quiz is what stops a later sweep from rubber-stamping "I looked again." Its questions must be committed **now**, while the impact graph is fresh in context — because by the time a lens sweep runs, there has been a `/clear` and the graph is gone. An auditor who didn't actually re-read the code cannot answer questions anchored to it.

**The quiz bank is generated during recon and cannot be built later.** The `quiz-bank` vault key is `writable_in_states = ["recon"]` (`enforcement/vault.toml`); the daemon rejects any staging after `recon_complete`. The `recon_complete` gate requires a `quiz_bank_generated` event, so **you cannot leave recon without a bank.**

Dispatch a **quiz-generation subagent** (its context is discarded — the main context never sees the answers). Instruct it to:

1. Read `docs/holtz/impact-graph.json` and the recon summary. For each of the 13 lenses (`python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/parse_lens_registry.py` for the list), pick anchor points from the graph — high-risk nodes, hot edges, the specific functions/classes/constants that lens cares about **in this project**.
2. For each anchor, author one multiple-choice question that someone who has not read that source gets wrong. Aim for ~5 questions per lens.
   - Ask what the code does in a specific case, an exact literal, an order of operations, a condition, or which branch runs. Pick details where a reader going by names, documentation or general knowledge would choose a wrong option.
   - Take the three wrong options from real identifiers, values and behaviours in the same file or its neighbours, each plausible to an expert who has not read it.
   - Keep the four options alike in length and detail. Spread the correct letters evenly over A to D. Do not give the answer away in the question.
   - Before staging one, answer it by elimination, general knowledge and good engineering sense. If that gets it right, replace it.
   - Check the answer against the lines that decide it.
3. Stage each question as it goes (one Bash call per question):
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/quiz_stage.py \
     --lens <lens> --question "<q>" --answer <A-D> \
     --option "<opt1>" --option "<opt2>" --option "<opt3>" --option "<opt4>" \
     --source "path/to/file.py::symbol" \
     --evidence '<the line of that symbol that decides the answer, copied exactly>' \
     --keyword <k1> --keyword <k2> --keyword <k3>
   ```
   A trusted courier hook (`quiz_capture.py`) captures each and appends it to the vault. Repeat `--evidence` when more than one line decides the answer. A question whose evidence is not in the symbol is not staged, and the hook says so: correct it and stage it again. Nothing is written to disk; the bank lives only in the daemon vault.
4. End when every lens has its questions. Report how many each lens has, and no question text.

Then check the questions blind and finalize, from the main context:

1. Dispatch `Agent(subagent_type="holtz:quiz-blind-reader", prompt="Take the quiz.")`. It has no tools. Its stop hook asks it the staged questions and drops the ones it gets right. Its last line starts `BLIND CHECK:`.
2. If that line asks for more questions, continue the quiz-generation subagent with the lenses and counts it names, or dispatch a new one with the same instructions. Then dispatch a new blind reader.
3. When the line says the bank is ready, finalize once:
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/quiz_stage.py --finalize
   ```
   This records `quiz_bank_generated`, which unblocks `recon_complete`. If the hook answers `NOT finalized`, do what it says and finalize again.

The subagent knows the answers because it wrote them — that is fine. The protection is temporal: the answers leave context at the next `/clear`, and the vault is unreadable by any Claude tool. A later sweep must re-read the code to pass. See [ARCHITECTURE.md](../../../docs/ARCHITECTURE.md) (Lens quiz) and issue #73.

Output: questions in the daemon vault; `quiz_bank_generated` in the ledger.
