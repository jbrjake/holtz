# Holtz Architecture

> v0.132.13 — Last verified: 2026-04-14

Holtz is a Claude Code plugin that audits codebases with TDD-driven bug hunting. Two auditors, 13 analytical lenses, a state machine to keep everyone honest. It keeps coming back until the codebase converges. It will steal your joy.

This is the map. What Holtz can do, where to find things, what still needs building.

---

## The 30-second version

Holtz (depth-first, methodical) and Justine (breadth-first, aggressive) independently audit a codebase. A merge agent reconciles their findings. Holtz fixes every critical and every high a user can reach with TDD, then rotates through 13 analytical lenses, fixing what each turns up, until the codebase passes clean from all perspectives. A state machine (Sahjhan) enforces the protocol because the auditor will absolutely skip steps if you let it.

```
                ┌──────────┐
                │  idle    │
                └────┬─────┘
                     │ run_start
                ┌────▼─────┐      ┌───────────────┐
                │  recon   │─────►│ Justine        │
                └────┬─────┘      │ (parallel)     │
                     │             └───────┬───────┘
                ┌────▼─────┐               │
                │  audit   │               │
                └────┬─────┘               │
                     │                     │
                ┌────▼─────┐    ┌──────────▼──┐
                │  merge   │◄───│ merge-agent  │
                │  ready   │    │ (sonnet)     │
                └────┬─────┘    └─────────────┘
                     │ merge_complete
                ┌────▼──────┐
                │ merge_done│
                └────┬──────┘
                     │ fix_loop_start
                ┌────▼──────────┐
                │ awaiting_clear│◄─── iteration_boundary (mid-loop, from fix_loop)
                └────┬──────────┘
                     │ resume (after /clear)
                ┌────▼──────┐
            ┌──►│ fix_loop  │
            │   └──┬───┬────┘
            │      │   │
            │      │   └──► pattern_analysis ────┐
            │      │                              │
            │   ┌──▼──────────────┐               │
            │   │ perspective_    │──► lens_rotate ──► audit
            │   │ clean           │         (next lens)
            │   └──┬──────────────┘
            │      │ (all 13 done)
            │   ┌──▼──────────────────┐
            │   │ all_perspectives_   │
            │   │ clean               │
            │   └──┬──────────────────┘
            │      │
            │   ┌──▼──────────────┐
            │   │ final_sweep     │
            │   └──┬──────┬───────┘
            │      │      │ (dirty)
            │      │      └───────────────────────┘
            │      │ (clean)
            │   ┌──▼──────────────────┐
            │   │ final_sweep_clean   │
            │   └──┬──────────────────┘
            │      │ converge
            │   ┌──▼──────────────┐
            └───│ converged       │
                └──┬──────────────┘
                   │
                ┌──▼──────────────┐
                │ finalized       │
                └─────────────────┘
```

---

## Agents

Four agents. Two have opinions about your code.

| Agent | Model | Role | Definition |
|-------|-------|------|------------|
| **Holtz** | opus | Primary auditor. Depth-first, methodical. Traces causal chains through three abstraction layers while the obvious bug sits in the next file over. | `agents/holtz.md` |
| **Justine** | opus | Secondary auditor. Breadth-first, fast. Kicks doors instead of picking locks. Finds what Holtz walks past. | `agents/justine.md` |
| **merge-agent** | sonnet | Punchlist merger. Reads the findings both auditors filed at the same place, decides which are the same bug, and moves on. The script does the rest. | `agents/merge-agent.md` |
| **quiz-blind-reader** | the session's | Has no tools. Answers the staged lens-quiz questions during recon, so the ones that can be guessed are dropped. | `agents/quiz-blind-reader.md` |

Holtz and Justine run in parallel during the audit phase. They write to separate directories (`docs/holtz/` and `docs/holtz/justine/`), maintain separate impact graphs, and don't talk to each other. The merge agent reconciles their findings after both finish.

Justine's full methodology lives in `skills/holtz/references/justine-skill.md` (32KB). Her backstory is at `skills/holtz/references/justine-backstory.md`. The backstory is load-bearing, not decoration. It drives her behavioral design: aggressive severity, value-checking tests, breadth-first scanning.

---

## Audit lifecycle

The audit has 21 steps (0-20) across 6 phases. Each phase has its own reference file so the auditor only loads what it needs for the current state.

| Phase | Steps | Sahjhan States | Reference | What Happens |
|-------|-------|----------------|-----------|--------------|
| Recon | 0-4 | `idle` → `recon` | `phase-recon.md` | Map the codebase. Build impact graph. Generate predictions. Dispatch Justine. |
| Audit | 5-8 | `audit` | `phase-audit.md` | Verify doc claims. Audit test quality against 18 anti-patterns. Adversarial code review through 13 lenses. |
| Merge | 9 | `merge_ready` → `merge_done` | `phase-merge.md` | Merge-agent reconciles Holtz + Justine punchlists. Produces unified worklist. |
| Fix Loop | 10-14 | `fix_loop`, `awaiting_clear`, `pattern_analysis`, `perspective_clean` | `phase-fix-loop.md` | Mandatory `/clear` before the first fix (`fix_loop_start` → `awaiting_clear` → `resume`). Each fix is delegated to a subagent (investigation + authoring); the orchestrator applies/commits/records. TDD cycle: failing test → minimal fix → hardening → blast radius → pattern analysis. Per lens. |
| Convergence | 15-16 | `all_perspectives_clean` → `final_sweep` → `final_sweep_clean` | `phase-convergence.md` | Final sweep across all lenses. If dirty, back to fix loop. If clean, converge. |
| Finalize | 17-20 | `converged` → `finalized` | `phase-finalize.md` | Update architecture baseline, living punchlist, pattern library. Write summary. |

All reference files live in `skills/holtz/references/`.

---

## The enforcement layer (Sahjhan)

Sahjhan is a daemon-based state machine and event ledger. Its job is preventing the auditor from skipping steps. The auditor has been remarkably creative about skipping steps.

The protocol is defined across several TOML files in `enforcement/`:

| File | What It Does |
|------|-------------|
| `transitions.toml` | State machine transitions with gates (SQL queries, file checks, command checks) |
| `events.toml` | Event type schemas for the ledger |
| `states.toml` | Valid audit states and attributes |
| `protocol.toml` | Obligation markers (TDD gate, pattern checks) |
| `hooks.toml` | Hook rules for pre/post tool use |
| `renders.toml` | Output formatting for status renders |
| `trusted-callers.toml` | Authorization for daemon commands |

**How it works in practice:** Every audit action emits an event to a JSONL ledger. State transitions have gates: SQL queries against the ledger, file existence checks, shell command checks. If a gate fails, the transition is blocked. You cannot declare convergence without having done the work.

Example gate from `transitions.toml` (the fix_commit transition):

```toml
{ type = "query", query = "item_has_blast_radius", expect = "true",
  intent = "this finding needs its own blast radius check since its last `fix_start`" }
```

`item_has_blast_radius` is a named query in `protocol.toml`: it looks for a `blast_radius` event that names the finding and is newer than its last `fix_start`.

Translation: you cannot commit a fix unless you ran blast radius analysis for that finding first. This gate exists because Run 19 had zero blast radius queries across an entire audit.

### Suite evidence

Four gates need "the test suite passes" to be true. Running the suite to find out is the obvious implementation and the expensive one — the fix loop used to run it three times per finding, ~4.7 hours across a 90-fix audit.

Instead, `enforcement/scripts/verify_suite.py` runs the suite **once** and records a restricted `suite_green` event carrying a hash of the working tree. It ignores `$PYTEST_ADDOPTS`, and leaves out only the tests recorded as `test_excluded` before the run left recon, which STATUS.md and SUMMARY.md list. The gates recompute that hash and read the ledger, so they are predicates rather than second executions.

Two mechanisms, and the difference between them is the safety argument:

- **The tree hash is an integrity claim.** It is content-addressed (the git tree oid), so `git commit` cannot invalidate a green it did not change — that is what collapses three runs to one. The agent cannot forge it: the event is `restricted`, the writer sits on a managed path, its SHA-256 is pinned in `trusted-callers.toml`, and it accepts no caller-supplied hash or result.
- **Impact-graph test selection is only a cost optimisation.** `--scope affected` runs the tests the graph says cover what changed, but the graph is agent-authored, so a bogus edge could narrow one `fix_commit`. It cannot survive the next `iteration_boundary`, which accepts `full` and nothing else. Every uncertainty in the selection — an unmapped file, a `conftest.py`, an empty collection — widens back to the full suite.

Full design, including the racy-index trap in the hash and the per-file widening rules: [docs/design/suite-evidence.md](design/suite-evidence.md).

### The lint gates

`set complete perspective` and `converge` run `enforcement/scripts/run_lint.py`, which runs the lint command recon recorded in `toolchain_recorded`. It passes a project recorded as having no linter, and STATUS.md and SUMMARY.md say that lint was not checked.

Nothing recorded after recon counts, so `recon_complete` runs `run_lint.py --can-run`. It refuses a lint command that does not start or takes over 30 seconds (the later gates give it 60), and an interpreter path that `suite_courier.py` would not accept or that does not run pytest. Lint errors pass there. A bare `python3` is not checked, so a project without pytest can still be audited.

The agent chose that command, so it runs only in the agent's sandboxed shell. `sahjhan status` evaluates gates too, and hooks run outside the sandbox. So a hook asks for `status --no-gates`, or sets `HOLTZ_IN_HOOK`, on which `run_lint.py` fails without running anything.

### Enforcement hooks

Python hooks in two locations:

**Plugin hooks** (`hooks/`): Registered in `hooks/hooks.json`, run by Claude Code's hook system.

| Hook | Event | Purpose |
|------|-------|---------|
| `_daemon_lifecycle.py` | PreToolUse | Detects daemon death, terminates audit. Matcher: `Bash\|Write\|Edit\|NotebookEdit`. Read-only tools and recovery commands (`sahjhan daemon start/stop`) pass through so the session remains usable for diagnosis. |
| `_sahjhan_bootstrap.py` | PreToolUse | Protects enforcement infrastructure, the audit's rendered documents and its ledgers from being written, moved or deleted, however the path is spelled. Reading them is allowed. Sends a shell write to source through the TDD gate as the agent that makes it, read from where the line's `cd` has put it. Refuses the sahjhan subcommands and events the agent may not use, and a call that would run on any config but the audit's own |
| `pre_tool_hook.py` | PreToolUse | Managed-path guard, TDD gate. Source is any file in a checkout of the project outside `docs/`, wherever the session sits |
| `commit_gate.py` | PreToolUse | Blocks commits with pending obligations |
| `post_tool_hook.py` | PostToolUse | Auto-records tool use events |
| `bash_guard.py` | PostToolUse | Verifies managed files weren't modified outside Sahjhan |
| `protocol_tracker.py` | PostToolUse | Tracks git commits and sahjhan commands |
| `quiz_capture.py` | PostToolUse | Trusted courier: stages lens-quiz questions into the daemon vault (#73) |
| `suite_courier.py` | PostToolUse | Trusted courier: records `suite_green` for a `verify_suite.py --record` the host reports succeeded. The suite runs inside the sandbox and cannot reach the daemon; this hook runs outside it and derives `tree_hash`, `commit_hash` and `scope` itself |
| `subagent_findings_check.py` | SubagentStop | Validates subagent output files exist |
| `lens_quiz.py` | SubagentStop | Three-phase lens validation (evidence → quiz → score) |
| `quiz_blind_check.py` | SubagentStop | Asks `quiz-blind-reader` the staged questions during recon, in batches, and drops the ones it gets right. Its `bank_status` decides when `quiz_capture.py` may finalize the bank |
| `spill_guard.py` | PostToolUse, SubagentStop | While `holtz-start`'s boundary is up, records each Bash output a subagent spilled to `tool-results/` (`persistedOutputPath`), and when that subagent stops adds a `Read(...)` deny for each one. The orchestrator's own spills stay readable |
| `stop_hook.py` | Stop | Blocks stop in non-terminal states, unless background agents are running (`background_tasks`) or the engine refuses the run because `enforcement/` changed under it. Stops the daemon of a finished run, not one armed since |
| `sandbox_control.py` | UserPromptSubmit | `holtz-start` / `holtz-stop`: starts the daemon with its socket outside the project tree, then raises or lowers the Claude Code sandbox that is the audit's actual boundary, with a `Read(...)` deny on the project's subagent transcripts. Exact match on the whole prompt, so only a human can reach it |
| `primer.py` | UserPromptSubmit | Injects resume context; probes daemon liveness and caller auth |
| `session_start.py` | SessionStart | Records `context_reset` when `source` is `clear`, `compact`, or `startup` — the only writer of the event that gates `awaiting_clear -> fix_loop` (#79) |

**Enforcement hooks** (`enforcement/hooks/`): The Python modules that implement the logic above.

| Module | Purpose |
|--------|---------|
| `_protocol_cache.py` | Enforcement state cache, `is_enforcement_fresh()`, shell segment parsing |
| `_resolve.py` | Sahjhan binary download/verification. `SAHJHAN_VERSION` is the single source of truth for the pin, with a SHA256 per platform; `scripts/check_sahjhan_pin.py` gates it |
| `lens_evidence.py` | Validates subagent actually read files and found keywords |

---

## Scripts

Python scripts in `skills/holtz/scripts/`. stdlib only, no external dependencies.

| Script | Purpose | Tests |
|--------|---------|-------|
| `boundary_check.py` | Recon's first command: reports whether this shell can reach the daemon socket. Probes the fact rather than an env var — `CLAUDE_CODE_SANDBOXED` is an input Claude Code reads, not one it sets inside sandboxed commands. | `test_boundary_check.py` |
| `quiz_stage.py` | Stages one lens-quiz question during recon by printing a marker `quiz_capture.py` collects; never touches the vault itself. | `test_quiz_stage.py` |
| `validate_punchlist.py` | Validates punchlist format, fields, severity. Supports `--filter-status`, `--resolved-before`, `--render` for filtered reads during convergence. | `test_validate_punchlist.py` |
| `impact_graph.py` | Knowledge graph for code entity relationships. 9 operations: add/prune nodes+edges, apply_edges (the links a lens sweep's report proposes, checked against the code), blast_radius (bidirectional BFS), drift_check. | `test_impact_graph.py`, `test_apply_edges.py` |
| `convergence_check.py` | Parses punchlist status counts, detects test runner output, tracks convergence. | `test_convergence_check.py` |
| `parse_lens_registry.py` | Extracts lens definitions from `lens-registry.md`. Classifies per-file vs cross-file scope. | `test_parse_lens_registry.py` |
| `pattern_brief_compact.py` | Compresses pattern library into compact briefs for subagent consumption. Three formats: oneliner, twoliner, structured. | `test_pattern_brief_compact.py` |
| `markdown_utils.py` | Code fence masking (CommonMark-compliant, handles nested fences). Prevents phantom items from code examples in punchlists. | `test_markdown_utils.py` |
| `profiler_plugin.py` | Token profiler plugin for session analysis. Step detection for Holtz phases. | `test_token_profiler_plugin.py` |

---

## Analytical lenses

13 lenses in `skills/holtz/references/lens-registry.md`. Each defines Focus, Scope (per-file or cross-file), Audit priorities, Failure modes, and Entry point.

Default 6 (every audit):

| Lens | Scope | What It Looks For |
|------|-------|-------------------|
| component | per-file | Internal correctness of individual modules |
| integration | cross-file | Assumption mismatches at module boundaries |
| security | per-file | Input validation, injection, auth bypass |
| error-propagation | cross-file | Error handling chains, swallowed exceptions |
| data-flow | cross-file | Data transformation correctness across layers |
| contract | per-file | API contract violations, type mismatches |

Extended lenses (7 more):

| Lens | Scope | What It Looks For |
|------|-------|-------------------|
| semantic-fidelity | cross-file | Naming vs actual behavior mismatches |
| temporal-protocol | cross-file | Ordering dependencies, lifecycle violations |
| public-contract | cross-file | Published API surface stability |
| concurrency | cross-file | Race conditions, shared mutable state |
| resource-lifecycle | per-file | Leaks, dangling handles, cleanup failures |
| idempotency | per-file | Non-idempotent operations that should be |
| observability | per-file | Missing logging, metrics, error attribution |

Per-file lenses run during initial file audits (Steps 7-8). Cross-file lenses get dedicated parallel subagents. Step 14 (lens sweep) does gap-fill for covered lenses and full sweeps for uncovered ones.

The lens quiz system exists because subagents will rubber-stamp "looks fine" if nobody checks. During recon a generation subagent derives per-lens questions from the impact graph and stages them, one at a time, through a trusted courier (`quiz_capture.py`) into the sahjhan daemon's in-memory **vault** — never to disk (the ledger is `cat`-readable, so on-disk answers would leak). The `quiz-bank` vault key is `writable_in_states = ["recon"]` (`enforcement/vault.toml`), so the daemon slams the staging channel shut at `recon_complete`; the `recon_complete` gate requires `quiz_bank_generated`, so you cannot leave recon without a bank. On a later lens sweep — after a `/clear` has wiped the graph and answers from context — `lens_quiz.py` reads the vault and quizzes the subagent, which must actually re-read the code to answer. The protection is temporal integrity, not answer secrecy from the recon author. See issue #73.

Each question carries its **evidence**: the code that decides the answer, copied from the symbol it is anchored to. The courier stages a question only if its evidence is there, and scoring drops one whose evidence a fix has since changed. The answer itself need not appear in the source, because an answer that can be found there as text can usually be guessed.

Before the bank is finalized, an agent with no tools takes the quiz (`agents/quiz-blind-reader.md`). `quiz_blind_check.py` hands it the questions when it stops, drops the ones it gets right, and says which lenses are short of five so the author can write more. `--finalize` is refused while a question is unchecked or a lens is short. After three checks a short lens is accepted, and a lens that would be left with nothing keeps its last questions, because `set complete perspective` needs a passed quiz from every lens. Each check leaves `quiz_blind_check` events with counts and no question text.

### What the lens quiz proves

That an agent has seen the code its lens asks about. Every sweep of a lens is asked, because each has an agent of its own. A pass is four of five, with three attempts, counted from the lens's last pass. `phase-fix-loop.md` (Sweep brief) tells the agent what the hook wants. Measured on tqdm with one model, giving it the questions with no tools and then again after it had read the files:

| Questions | No tools | After reading |
|---|---|---|
| Answer had to be text in the source (run 2's quiz) | 64 of 64 | not measured |
| Written to the instructions in `phase-recon.md` | 26 of 75 | 25 of 25 |
| Those, less the ones a blind check drops | 10 of 98 | all |
| Written as a one-off to be as hard as possible | 12 of 40 | 20 of 20 |

Blind guessing gets one in four. What it does not prove:

- **That no lens can be guessed.** One of the five lenses in the second row was passed blind in two of three tries, because the author of a question knows its answer and cannot tell which ones give themselves away. The blind check takes most of those out, not all. The third row pairs the second row's runs, one as the check and another as the guesser; it is not a measurement of a whole audit.
- **That the blind reader tried.** The agent under audit dispatches it, and could tell it to answer wrongly. Every question would then stay, as if there were no check.
- **That the code was read before the question was asked.** An agent can look an answer up once it has seen the question. Three of run 2's thirteen sweeps did.
- **That the sweep was thorough.** Five questions touch five places.

---

## Pattern library

21 bug patterns in `skills/holtz/patterns/`. Each has detection heuristics, code examples, and grep commands. Language-tagged, reusable across projects.

Current patterns: dual-parser-divergence, regex-newline-leak, doc-spec-drift, code-fence-unaware-parsing, missing-edge-case-handling, incomplete-layer-isolation, resource-leak, uncontrolled-amplification, error-destruction, cache-coherence-failure, silent-semantic-mismatch, implicit-ordering-dependency, dead-code-latent-path, concurrency-violation, cross-language-dead-interface, numeric-precision-exhaustion, string-config-coercion, drop-in-wrapper-divergence, partial-transformation, import-time-optional-integration, sink-format-leak.

A run stages the new patterns it finds in `docs/holtz/pattern-submissions/`, and submits them only when you ask (`references/pattern-contribution-protocol.md`). A compact brief (`docs/holtz/patterns-brief.md`) is generated for subagent consumption via `pattern_brief_compact.py`.

18 test anti-patterns in `references/anti-patterns.md`, tiered by severity (actively harmful → false security → missed opportunities).

---

## Runtime artifacts

Everything Holtz produces goes in `docs/holtz/` in the target project:

```
docs/holtz/
├── recon/                    # Steps 0-4 output
│   ├── step0-project-overview.md
│   ├── step1-toolchain.md
│   ├── step2-code-signals.md
│   ├── step3-recon-summary.md
│   └── 0h-predictions.md    # Predictive recon output
├── audit/                    # Steps 6-8 output
├── justine/                  # Justine's parallel output
│   ├── recon/
│   ├── STATUS.md
│   └── PUNCHLIST.md
├── impact-graph.json         # Knowledge graph (persists across runs)
├── architecture-baseline.md  # Structural snapshot (persists)
├── LIVING-PUNCHLIST.md       # Cross-run vulnerability model
├── patterns-brief.md         # Compact pattern summary
├── STATUS.md                 # Current run state (rendered by Sahjhan)
├── HANDOFF.md                # What the next context needs after /clear (rendered by Sahjhan)
├── PUNCHLIST.md              # Current run findings (rendered by Sahjhan)
├── PUNCHLIST-ARCHIVE.md      # Closed findings (rendered by Sahjhan)
├── DEFERRED.md               # Deferred findings (rendered by Sahjhan)
├── MERGE-REPORT.md           # Merge statistics (written by the merge agent)
├── SUMMARY.md                # Final audit report (rendered by Sahjhan)
└── archive/                  # Historical runs (JSONL ledgers)
```

The six rendered files above are **read-only** — produced from the Sahjhan ledger, and direct writes are blocked. `MERGE-REPORT.md` is the merge agent's own judgment-based analysis, so it is written by hand and deliberately not guarded.

---

## File layout

```
holtz/
├── .claude-plugin/
│   └── plugin.json           # Plugin manifest
├── agents/
│   ├── holtz.md              # Primary auditor agent
│   ├── justine.md            # Secondary auditor agent
│   ├── merge-agent.md        # Punchlist merger agent
│   └── quiz-blind-reader.md  # Takes the lens quiz with no tools, in recon
├── skills/holtz/
│   ├── SKILL.md              # Main skill (rigid, 281 lines)
│   ├── references/           # 24 reference docs (phase procedures, formats, protocols)
│   ├── patterns/             # 21 bug pattern files
│   ├── scripts/              # 7 Python scripts
│   └── examples/             # Sample punchlist
├── hooks/
│   ├── hooks.json            # Hook registration
│   ├── _common.py            # Shared utilities
│   ├── subagent_findings_check.py
│   └── ... (see Enforcement Hooks table)
├── enforcement/
│   ├── transitions.toml      # State machine
│   ├── events.toml           # Event schemas
│   ├── states.toml           # State definitions
│   ├── protocol.toml         # Obligations
│   ├── hooks.toml            # Hook rules
│   ├── renders.toml          # Output formatting
│   ├── trusted-callers.toml  # Daemon auth
│   ├── hooks-manifest.json   # Required hooks registry
│   ├── quiz-bank.json        # Lens validation questions
│   ├── templates/            # Tera templates for rendered files
│   ├── hooks/                # Enforcement Python modules
│   └── scripts/              # Enforcement utilities
├── scripts/
│   ├── generate-changelog.py     # Changelog from conventional commits
│   ├── contract_gate.py          # Skill-to-hook contract verification
│   ├── refresh_hook_schema.py    # Hook output schema generator
│   ├── pre-release-check.sh      # Pre-release gate (ruff, mypy, tests, coverage, smoke)
│   ├── install-hooks.sh          # Git hook installer + settings.local.json setup
│   ├── check_contract_test_sync.sh # CI gate: skill changes need contract test updates
│   ├── smoke-test-hooks.sh       # Hook JSON validation via Claude CLI
│   ├── vendor-sahjhan.sh         # Binary vendoring
│   ├── session-to-cast.py        # Session → asciinema conversion
│   ├── migrate_legacy.py         # Legacy archive migration
│   ├── hash-trusted-callers.sh   # Compute SHA256 hashes for trusted-callers.toml
│   ├── holtz_split_session.sh    # Session splitting orchestrator
│   ├── capture_test_fixtures.sh  # Test fixture capture
│   └── token_profiler/           # Token profiling toolkit (7 modules)
├── tests/                        # 55 test files
└── docs/
    ├── ARCHITECTURE.md       # You are here
    ├── holtz/                # Runtime artifacts (see above)
    ├── design/               # Design docs
    ├── research/             # Convergence data and analysis
    ├── superpowers/
    │   ├── plans/            # Implementation plans
    │   └── specs/            # Design specs
    ├── case-studies/         # External codebase audit case studies
    ├── diagrams/             # SVG/DOT diagrams
    ├── incidents/            # Containment breach postmortems
    └── runs/                 # Session recordings and walkthroughs
```

---

## Test suite

55 test files. Quick run (no coverage):

```bash
python -m pytest
ruff check .
mypy --explicit-package-bases skills/holtz/scripts/ hooks/ enforcement/hooks/
```

Full run with coverage gate:

```bash
python -m pytest --cov=skills/holtz/scripts --cov=hooks --cov=enforcement/hooks --cov-report=term-missing --cov-fail-under=80
```

Coverage runs only from the main agent session. Concurrent pytest processes (subagents, parallel sessions) deadlock on the `.coverage` SQLite file.

---

## Cross-harness compatibility

Holtz is a Claude Code plugin, but the architecture is portable. The skill, patterns, reference docs, and seed patterns are markdown. The scripts are standalone Python. The enforcement hooks are shell scripts that call Python. None of it depends on Claude Code internals beyond the plugin loading convention.

**Cursor.** The skill markdown works as a `.cursorrules` file or project-level instruction. The hooks need adaptation — Cursor doesn't have a PreToolUse/PostToolUse hook system, so enforcement would move to the prompt layer. The scripts and patterns transfer unchanged.

**Codex CLI.** The skill works as an `AGENTS.md` instruction. Codex CLI supports tool-use patterns similar to Claude Code. The main gap is subagent dispatch — Justine's parallel audit would need to run as a separate Codex session rather than an inline subagent. The convergence loop, impact graph, and pattern library all work as-is.

**Other harnesses.** Any system that can (1) inject a system prompt, (2) run shell commands, and (3) read/write files can run the core audit loop. The enforcement hooks are the hardest part to port — they require event-driven gates that most harnesses don't support natively. Without hooks, the process still works but relies on advisory compliance, which is how Holtz ran for his first seven runs before the hooks existed. It works. It works less reliably.

---

Spec/plan implementation status and remaining work tracked separately in [SPEC-STATUS.md](SPEC-STATUS.md).
