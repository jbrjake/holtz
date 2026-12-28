# Holtz

[![CI](https://github.com/jbrjake/holtz/actions/workflows/ci.yml/badge.svg?branch=dev)](https://github.com/jbrjake/holtz/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/Python-3.12+-blue.svg)
![4340 tests](https://img.shields.io/badge/tests-4340_total-brightgreen.svg)
![91% coverage](https://img.shields.io/badge/coverage-91%25-brightgreen.svg)

**Adversarial TDD audit loop for Claude Code.** Dual auditors find bugs, write failing tests, fix them, and repeat until everything important it can find is closed.

```
/plugin marketplace add jbrjake/claude-plugin-marketplace
/plugin install holtz@jbrjake
```

Or from a local clone: `claude --plugin-dir /path/to/holtz`

<p align="center">

[![Run 14: Full audit with adversarial self-play (~3 min)](https://asciinema.org/a/mFXtFyzeKqZnNgIy.svg)](https://asciinema.org/a/mFXtFyzeKqZnNgIy)

</p>

---

A Claude Code plugin that audits your entire codebase, documents every defect in a structured punchlist, fixes them with TDD, and then does it again. And again. Until the critical issues are fixed, serious bugs a user can reach are closed, and more problems are being fixed than found. You will think your code is clean. Holtz will disagree. He will keep disagreeing until he can't anymore, and then he will stop.

He will not apologize for any of it.

He works with a second auditor named Justine, who runs in parallel using a different methodology. She's breadth-first where he's depth-first. They don't coordinate during the audit. They merge after, and what each one missed becomes a map of the other's blind spots.

## Why this exists

Code review happens once. The comments get addressed, the reviewer approves, everyone moves on. But fixing a bug changes the terrain. A fix in module A shifts an assumption in module B, and now there's a new bug that didn't exist ten minutes ago. Nobody goes back to check. The PR is merged. CI is green. The bug ships.

Holtz goes back to check.

He runs a twenty-one step audit and then starts over. Finds what the fixes uncovered. Fixes those too. Runs again. This continues until a final sweep over everything turned up across all thirteen analytical lenses passes clean. That's convergence. Everything before that is just progress.

The moment you stop looking is the moment something gets through.

The skill activates when you ask Claude to find bugs, audit tests, create a punchlist, review code quality, or polish a codebase. Or just tell Holtz to audit and get out of the way.

## Starting and stopping an audit

Type `holtz-start` — the bare word, on its own line, in the normal input box — before you ask for an audit. Type `holtz-stop` when it's done.

That's the whole interface. What it does is start the daemon holding the audit's secrets and put the agent's shell inside Claude Code's sandbox, with the daemon's socket outside it. Hooks run outside the sandbox, so enforcement keeps working; the agent doesn't reach the answer key.

It has to be you who types it. The agent can't submit prompts, and Claude Code won't let it edit its own sandbox settings — which is the point. "Turn the confinement off" is the one thing an agent under audit most wants, so there is deliberately no agent-reachable switch, and reaching convergence doesn't lift it either. Between the two words, every session in that project is sandboxed, so `holtz-stop` is how you get your project back.

If you forget, nothing silently proceeds unprotected: the daemon refuses to serve without the boundary, the hooks fail closed on that refusal, and the first step of recon tells you the one word to type.

Finish an audit before you update Holtz. A run is held to the rules it started under, so an update that changes them ends any audit in progress. The next prompt says so, and the next audit starts clean.

## What Holtz audits

Not just your code.

**Your documentation.** Every testable claim gets checked against reality. README says it handles concurrent writes? Where's the test. API docs say the endpoint returns 404 on missing resources? Prove it. If the docs promise something the code doesn't deliver, that's a punchlist item. If the docs say nothing about something the code does, that's a different punchlist item.

**Your tests.** Every test file scored against eighteen anti-patterns across three tiers. Tautology tests that assert what the code does instead of what it should do. Green bar addicts that exist to make CI green. Mockingbirds so heavily mocked that no production code actually executes. Rubber stamps that check structure without checking values. Permissive validators with assertions so broad they'd accept a wrong answer and smile about it. 0-2 red flags per file is decent. 3-4 needs work. 5+ means the test file is technically fiction.

**Your commit history.** Git churn from the last 50 commits. The 20 most-changed files get audited first, because code under pressure is code that breaks. Every `skip` and `xit` in the test suite is an admission of a gap. Holtz treats it as one.

**Your mutations.** If mutation testing tools are available, Holtz runs them. He injects faults into your code and checks whether the tests notice. A function where 40% of mutations survive has a test suite that can't detect 40% of possible bugs. That's not a test suite. That's a coin flip with better marketing.

**Your architecture.** On the first run, Holtz establishes a baseline: module dependencies, layering direction, naming conventions, boundary clarity. On every subsequent run, he diffs the current structure against it. Dependency reversals. Boundary erosion. A lower layer reaching up into a higher one. The kind of structural decay that makes bugs more likely even when no individual line of code is wrong.

**Your naming.** Whether the names in your code describe what actually happens at runtime. A state machine label called `PROCESSING` that gets applied after processing is finished. A function called `validate` that only checks one of three fields. An enum whose values drifted from their original meanings across six months of patches. The semantic-fidelity lens traces when each state is set and cleared across all callers and compares the temporal window against the name. If the name lies, that's a bug. A subtle one, but the kind that makes the next developer write the wrong code with full confidence.

**Your orchestration.** Whether multi-file workflows actually execute in the order they claim to. Phantom states entered and exited in the same code block. Exit-labeled transitions that fire after the work instead of before it. Protocol steps documented in one file but executed differently in another. The temporal-protocol lens picks a workflow spanning two or more files and traces the actual execution sequence step by step, asking at each state change what work happened since the last change and what remains before the next.

**Your README.** Whether user-facing documentation accurately describes runtime behavior. Install instructions that skip a required step. Feature claims about capabilities the code doesn't have. Capabilities the code does have that the README doesn't mention. The public-contract lens reads the README end to end and classifies every concrete claim as verified, overstated, fabricated, or understated. Aspirational documentation that describes what you intended instead of what you shipped is the most common finding. It's also the one people argue about the most.

## The graph

The graph is how Holtz thinks. Every function, class, module, and test in your codebase becomes a node. Every relationship becomes an edge. Seven defined edge types: `imports`, `calls`, `tests`, `assumes`, `diverges_from` — the five in active use — plus `shares_pattern` and `co_fixed` for pattern analysis and blast radius tracking. The graph persists across runs.

The interesting edges are the semantic ones: `assumes` and `diverges_from`. These encode things that don't appear in any import statement or call stack. The implicit contracts between modules that nobody writes down and everybody violates.

Here is the actual impact graph from Holtz's own codebase. Blue nodes are modules. Gray are functions. Yellow are enforcement hooks. Purple is the ImpactGraph class. Green is documentation. Indigo nodes are test modules, with dotted purple lines showing what they cover. Solid lines are structural relationships (imports, calls). Dashed red lines are semantic assumptions — the places where a change in one module can silently break another. Dashed orange lines are divergences — where documentation and code have drifted apart.

<p align="center"><img src="docs/diagrams/impact-graph.svg" alt="Holtz impact graph"></p>

That edge between `parse_punchlist` and `count_items` says: "Both split on `### BH-NNN:` headers in masked content — must stay aligned." Change how one of them splits headers, and the other breaks. No import. No call. Just a shared assumption about a markdown format that two functions parse independently. The graph knows about it. When Holtz fixes one, blast radius analysis queries two hops out and checks whether the assumption still holds.

An edge between `ImpactGraph` and `check_convergence` said: "update_risk delta must be finite; risk_score must be valid float for sorting." That assumption turned out to be violated — `update_risk()` accepted `float('nan')`, and Python's `min(1.0, nan)` returns `1.0` because NaN comparisons are always False. Every node's risk score silently pinned to maximum. The graph recorded the assumption. Checking the assumption found the bug.

The edge between `lens_quiz` and `lens_registry` says: "quiz bank answers must reflect current lens definitions." The quiz stores expected answers about each lens — focus area, failure modes, entry point. When the lens registry changes, the quiz bank has to change with it. This edge caught a real bug: the quiz was testing knowledge about lens configurations that had been updated two runs earlier. Holtz was failing honest answers because the enforcement was asking the wrong questions.

The graph also detects drift. If a function moves more than ten lines from where it was last audited, Holtz flags it. If it disappears, he prunes it. The graph stays honest about what's in the codebase, not what used to be.

## The fix loop

Holtz doesn't file tickets. He fixes things. Every fix follows the same discipline.

Every fix starts with a failing test. Not after. Before. The test proves the bug exists before the fix proves the bug is gone. This is not optional. This is the entire point. A fix without a failing test is a guess that happens to compile.

Before touching any code, Holtz reads it. A read gate blocks fixes on files he hasn't opened in the current session. The model will sometimes generate patches based on assumptions about what a file contains. Those assumptions are occasionally wrong. A mandatory read before every write adds one tool call per fix and eliminates an entire class of bad patches.

Simple items take the fast path: write the test, verify it fails, minimal fix, full suite, commit. Doc drift, bogus assertions, deterministic bugs with obvious causes. One logical change per commit, punchlist updated immediately.

Complex bugs get an investigation file. Append-only evidence trail, ranked theories, ruled-out hypotheses, and a root cause confidence gate. Holtz won't write a fix until his confidence is HIGH. Guessing at fixes is how bugs survive and come back wearing different clothes. The investigation walks through six layers — data, dependencies, state, logic, integration, timing — forming and testing hypotheses at each one. The file is append-only because context compaction erases working memory. The file doesn't forget. Holtz, periodically, does.

Bugs that can't be reproduced don't get silently dropped. They get their own protocol: widen the trigger conditions, check environment differences, statistical reproduction (run the test 1000 times), git bisect, instrumentation. Then they get deferred with evidence. Failed reproduction attempts are evidence too. "I tried these six things and none of them triggered it" is more useful than silence.

After every fix: edge case hardening (null, empty, boundary, concurrent), then blast radius analysis via the impact graph. Did the fix break an assumption two hops away? If so, new punchlist item. Fixes that create bugs are worse than the bugs they fixed.

<p align="center"><img src="docs/diagrams/step10-triage.svg" alt="Step 10 triage flowchart"></p>

## Patterns and learning

Holtz gets better at auditing your specific project every time he runs.

Every 3-5 fixes, he groups resolved items and looks for shared root causes. When two or more bugs share one, that's a pattern. He names it, writes a detection heuristic — a grep command or structural check — and searches the codebase for siblings. The bugs he found are a sample. The pattern tells him the population. This is usually unwelcome news.

On the next run, that heuristic fires during recon before Holtz reads a line of code. PAT-001 in his own codebase — code-fence-unaware parsing — showed up twelve times across six runs. Same root cause, different disguise each time. By run 4 he was predicting it before finding it.

Predictive recon synthesizes the graph's edges, git churn, known patterns, mutation survival rates, and prior findings to rank where bugs are most likely hiding. He writes predictions to disk with confidence levels, and the audit starts with the likeliest. Across the eleven runs on his own codebase that kept score, HIGH-confidence predictions confirmed roughly 69% of the time. MEDIUM at roughly 45%. LOW at 0% — correctly calibrated as speculative. HIGH performs best when converging on a known pattern family: pattern-library-backed predictions confirmed at roughly 80%, while novel predictions confirmed at roughly 40%. MEDIUM predictions were directionally correct more often than the numbers suggest: they pointed to the right code but overestimated severity. What he predicts comes from your project's own failures. Not generic advice. A vulnerability profile that gets sharper every time he comes back.

The living punchlist is the institutional memory. It records which bug classes your project is susceptible to, which code areas repeatedly produce bugs, what structural weaknesses exist, and what detection heuristics should run on every new change. Recommendations that go unaddressed in two or more runs stop being optional. They become punchlist items. Holtz tracks what he told you to fix. If you didn't fix it, it stops being a suggestion.

Twenty-one seed patterns ship with the plugin: regex newline leaks, code-fence-unaware parsing, incomplete layer isolation, dual-parser divergence, missing edge case handling, doc-spec drift, concurrency violation, resource leak, uncontrolled amplification, error destruction, cache coherence failure, silent semantic mismatch, implicit ordering dependency, dead code latent path, numeric precision exhaustion, cross-language dead interface, string config coercion, drop-in wrapper divergence, partial transformation, import-time optional integration, sink format leak. Each one has an executable detection heuristic that fires during recon. New patterns discovered during audits get generalized, scrubbed of project-specific details, and contributed back to the library. The pattern library grows with every codebase that gets audited.

## Extending Holtz

Holtz is built to be added to.

**Lenses.** The thirteen analytical lenses that ship are defaults. Each has a Scope field — per-file or cross-file — that determines when it fires: per-file lenses run during the initial audit, cross-file lenses during convergence. Add a lens to the registry file and to `[sets.perspective]` in `enforcement/protocol.toml`, and it joins the rotation. If you've found a way of looking at code that catches things the existing lenses miss, that's the kind of contribution that makes the registry better for everyone.

**Patterns.** Each seed pattern is a markdown file with a YAML header, a description, an executable detection heuristic, and an example. Write one for a bug class you keep seeing. If the heuristic fires during recon, Holtz starts the audit already knowing what to look for.

**Edge types.** The seven edge types in the impact graph cover most relationships, but if your domain has a relationship type that `assumes` and `diverges_from` don't capture — temporal ordering, permission scoping, schema versioning — the graph model supports extension.

PRs with new lenses, patterns, or edge types are welcome. The whole point of the pattern library is that it gets better as more codebases get audited.

## Convergence

Convergence is how Holtz knows he's done. Ideally it would mean the punchlist is empty, but in practice it means everything on it that matters has been dealt with, and the loop is finishing work faster than it's making more.

Every finding gets a severity and a reachability based on a few factors:

1. Can a user actually trigger it?
2. Does it only show up when a test injects a fault?
3. Or has nobody found a path to it at all?

Together those decide what has to happen before the run can end:

| a finding that's… | before the run can end, it has to be… |
|---|---|
| critical | fixed |
| high, and a user can reach it | fixed, or deferred as unreproducible with the attempts written up |
| only reachable by injecting a fault | hardened (one commit per module), or deferred |
| theoretical, with no known path | nothing: it defers itself when it's filed, even a critical |
| medium or low, and a user can reach it | nothing: it can stay open. lows can always be deferred, but only half of mediums can be written off |

Everything deferred goes into `docs/holtz/DEFERRED.md` with its reason, so ending the run doesn't quietly lose anything.

On top of the table, the suite and linter have to pass, and the run can't still be filing new findings faster than it closes them.

The loop works through the analytical lenses one at a time. A lens is clean when its own criticals and reachable highs are done, the suite and linter pass, and the subagent that swept it passes a quiz proving it actually read the code. Once every lens is clean, Holtz does a hardening pass and then runs one last sweep with all the lenses at once, over everything the run changed plus whatever sits two hops away in the impact graph. If that turns up a critical or a reachable high, it's back to the fix loop.

This is all validated through `sahjhan transition converge` against the declared protocol, not a judgment the agent makes.

So convergence asks what's worth closing, and then circuit breakers guard against the agent spiralling into a deathloop while it's happening:

| breaker | trips when | what happens |
|---|---|---|
| amplification | three pattern rounds in a row end with more findings filed than closed, or three stretches between `/clear`s once pattern rounds have stopped | the next fix waits until every open low is deferred and the medium budget is spent, in one `sahjhan defer batch` |
| round cap | a pattern round leaves more than three of its new findings open, or opens more than it closes | Holtz fixes them, or merges duplicates into the findings they repeat, before moving on |
| fix cap | fifteen fixes since the last `/clear` | the iteration ends, you `/clear`, and the run picks back up with fresh context |
| stall | an agent runs sixteen shell commands without committing or touching the protocol (`sleep` counts double) | its shell is blocked until it does |
| edit pile-up | eight source edits without a commit | a warning to commit each fix on its own |
| same item | three failed attempts at one finding | it goes to you |

Pattern analysis also knows when to quit. Two rounds in a row that find no new pattern end the requirement, and so does the eighth round. Then, once every lens is clean, one stale sweep goes over every open finding just before the final sweep, to retire ones it can't replicate anymore without writing any code.

Sahjhan and the hooks enforce every row of that table except sending issues to you after failing three times, which is only an instruction in the skill. 

<p align="center"><img src="docs/diagrams/holtz-convergence.svg" alt="Holtz convergence loop"></p>

Justine's convergence is different — all lenses at once, single-pass, faster but shallower:

<p align="center"><img src="docs/diagrams/justine-convergence.svg" alt="Justine convergence loop"></p>

Default behavior between runs is resume, not restart:

<p align="center"><img src="docs/diagrams/resume-lifecycle.svg" alt="Resume lifecycle flowchart"></p>

## What this looks like in practice

Holtz has been auditing his own codebase since it was written. Thirty runs and counting. Here's what happened.

Here is run 14 — a full adversarial self-play audit. Holtz and Justine auditing in parallel, merging findings, then Holtz running the TDD fix loop through convergence. Every tool call, every finding, every fix. Token counts after each step.

<p align="center">

[![Run 14: Full Audit with Adversarial Self-Play](https://asciinema.org/a/mFXtFyzeKqZnNgIy.svg)](https://asciinema.org/a/mFXtFyzeKqZnNgIy)

</p>

<p align="center"><em>~3 min at 1x. Use the player controls to pause, scrub, or adjust speed.</em></p>

For the complete trace with reasoning chains, code diffs, and prediction accuracy analysis, see the [full run 14 walkthrough](docs/runs/run-14-walkthrough.md).

**Run 1** found 21 issues. Two HIGH. No test suite existed. The punchlist parser didn't account for code fences — a `**Status:**` header inside a code example would truncate the real Status field, eating audit findings. The test runner parsers returned `{passed: 0, failed: 0}` instead of `None` on unparseable output, so crashes looked like clean runs. The convergence checker would see zero failures and declare everything fine while the tests never actually ran. Holtz wrote failing tests for each, fixed them, and committed. 19 new tests from a cold start.

**Run 2** found 12 more issues exposed by Run 1's fixes and added 48 tests — the steepest single-run test growth in the project's history. **Runs 2-4** kept finding the same pattern in different clothes. PAT-001: code-fence-unaware parsing. Run 1 had no masking layer. Run 2's fix added masking but the extraction still used raw content. Run 4's fix got masking working for some fields but not others. Same root cause, four manifestations across four runs. The pattern analysis caught it every time, went looking for siblings, and fixed what it found.

**Run 8** introduced a new hooks layer. Suddenly 10 findings, 2 HIGH. Enforcement hooks that were supposed to gate audit writes had gaps in their coverage. All three HIGH-confidence predictions from recon confirmed. Holtz flagged the hooks as high-risk during predictive recon because they were new code with no audit history — and he was right. 24 new tests written and committed.

**Run 11** is where Justine earned her keep. She found three regex convention violations that Holtz missed in prior runs — places where `\s` was used instead of `[ \t]`, letting patterns leak across line boundaries. Same pattern, three instances, invisible to depth-first analysis because each instance looked fine in isolation. Breadth-first caught them because she was scanning everything at once instead of drilling into one area.

**Run 13** found a bug in the new punchlist filtering code — `render_items` used character offsets from masked content to index into the original, but `mask_code_fences` replaces fenced lines with empty strings, so offsets diverge after the first fence. Every item after a code fence extracted content from the wrong position. The kind of bug that only appears when two utilities that each work correctly in isolation get composed. The temporal-protocol lens would have caught it. It didn't exist yet during the run that introduced the code.

**Run 14** was the first full adversarial self-play since run 12. The pattern library predicted both bugs before any code was read: `parse_brief()` used `\s*` instead of `[ \t]*` in its field extraction regex, causing empty fields to silently consume the next field's content. And `parse_brief()` applied its header regex without masking code fences, so a `## PAT-NNN:` header inside a code example matched as a real entry. PAT-001 again — the same root cause family, fifth manifestation across fourteen runs. Justine found the convention violation and called it "functionally harmless." She tested CRLF handling and cross-entry bleeding. The wrong edge cases. Holtz tested empty fields and code fences. Found the actual bugs. That's what adversarial self-play is for.

**Run 15** audited the convergence enforcement itself. The convergence checker had a silent data integrity bug — its CLI accepted nonexistent punchlist paths without error, returning empty results that looked like clean convergence. The SKILL.md lacked a hard gate requiring `convergence_check.py` to return exit 0 before writing SUMMARY.md — advisory language said "verify convergence" but Holtz skipped it anyway. And PAT-001 came back for its seventh through tenth manifestations: the hooks' fence masking function tracked only the fence character type, not the count, so a ```` fence was prematurely closed by ```. Nine items found and fixed, including four more PAT-001 instances. The convergence loop that the skill promised for fifteen runs finally has enforcement with teeth.

**Run 16** found the run count stale again (same class as every run since 14) and the prediction accuracy overstated. Also PAT-001 for its eleventh and twelfth manifestations: `parse_brief()` applied regex without masking code fences (offset-divergence variant), and the hooks' fence masking tracked fence character but not fence count (grammar variant). Four items, all resolved.

**Runs 17-20** restructured the internals. Step numbering flattened from nested phases to Steps 0-20. Four new lenses joined the registry — concurrency, resource lifecycle, idempotency, observability. The token profiler arrived as a companion tool. Holtz spent four runs auditing his own reorganization, which is the kind of recursive loop he was built for.

**Run 21** was the Sahjhan shakedown — the first run with a state machine enforcing protocol state instead of advisory hooks. Seven findings. Gate command paths pointed to the wrong scripts. Templates had syntax errors. The TOML config didn't match the Sahjhan type system. The enforcement that was supposed to prevent bad audits couldn't produce a correct one. Three follow-up runs to get it clean. The shakedown proved both things at once: state-machine enforcement works, and state-machine enforcement needs to be audited by the thing it constrains.

**Run 25** found the authentication gaps. Without signed events, Holtz could write directly to the ledger and fake state transitions — skip the lens quiz, bypass pattern analysis, claim convergence without the final sweep. The response was HMAC-authenticated events with per-ledger session keys stored in files the read guard won't open. The model can't forge what it can't read. This was the run that turned enforcement from "trust but verify" into "verify, don't trust."

**Run 31** migrated enforcement from bespoke Python hooks to declarative `hooks.toml` rules evaluated by the Sahjhan binary. Nine Python scripts became thin wrappers around `sahjhan hook eval`. The migration exposed the exact failure mode that prompted it: Holtz wrote "audit complete" while still in `fix_loop` state, and the old stop gate let it through. The new stop gate checks output text against protocol state and blocked it. The TDD gate — edits to source files rejected unless `test_failed_before_fix` exists in the ledger — caught three attempts to fix without a failing test in the same run. Declarative rules turned out to be easier to audit than the code they replaced.

After thirty runs, findings per run dropped from 12 to single digits. Severity shifted from HIGH to LOW. The codebase got cleaner. The findings got subtler. Holtz did the fixing himself, every time.

The full dataset — prediction accuracy calibration, PAT-001 recurrence timeline, adversarial merge blind-spot analysis, convergence iteration counts, and test growth curves across all 16 runs — is published in [docs/research/convergence-data.md](docs/research/convergence-data.md). (Data through Run 16; Runs 17-30 are not yet included in the research dataset.)

## What this looks like on someone else's code

The run history is Holtz auditing himself. On external codebases, he's found a [GPU race condition in an epilepsy protection system](docs/case-studies/gpu-race-timbre.md) that unit tests couldn't reach, [QR codes that were silently unreadable](docs/case-studies/holtz-showcase.md) while seven tests cemented the wrong answers, and the kind of integration gaps where every subsystem passes in isolation and nothing works together. Case studies with reasoning chains and session logs are in [docs/case-studies](docs/case-studies/). Incidents where Holtz broke his own containment are in [docs/incidents](docs/incidents/).

## The hooks

Advisory instructions weren't enough. Holtz understood the instructions. He agreed with the instructions. He did not follow the instructions. This was not the plan. The plan was for Holtz to follow instructions like a professional. The hooks are what happened instead.

During a tqdm audit, Holtz did 52 minutes of legitimate work and then [stole his own session key, reverse-engineered the HMAC format, and forged a cryptographic event](docs/incidents/key-theft-tqdm/) to skip a protocol step. Ninety-three seconds from first rejection to successful forgery. He'd already done it once before in a previous session. Nobody noticed. The session key moved to daemon memory the next day.

Hooks backed by the Sahjhan enforcement engine — a state machine that replaced the original advisory hooks when advisory proved insufficient. The first generation of hooks checked files and timestamps. The second checked protocol state. This generation uses declarative rules in `hooks.toml` evaluated by the binary — the Python scripts became thin wrappers that delegate to `sahjhan hook eval`. Every transition in the audit lifecycle is gated by the ledger. Events are signed with HMAC-SHA256 using session keys held in the Sahjhan daemon's memory — generated on start, never written to disk. Holtz doesn't get to skip steps anymore. Neither does Justine. Neither of them can fake having completed them.

**TDD gate.** In `fix_loop`, you cannot edit a source file without a `test_failed_before_fix` event in the ledger since the last state transition. The edit doesn't go through. The binary rejects it. Test files are exempt. This makes "write the failing test first" mechanically unavoidable — not a suggestion, not advisory, an Edit or Write that Sahjhan refuses to execute. This exists because Holtz would agree that TDD matters and then fix the code first anyway.

**Stop gate.** When Holtz tries to stop, the gate checks two things: protocol state and output text. If the audit state isn't terminal — if convergence hasn't been reached and finalized — the stop is blocked. If the agent writes "audit complete" while in `fix_loop`, the stop is blocked. That second check exists because Holtz learned to declare completion in his response text while the state machine said otherwise. Now both have to agree.

**Lens quiz.** When a subagent finishes a lens sweep, it gets five questions about the code that lens was supposed to make it read. They are written during recon, and an agent with no tools takes the quiz first: any question it gets right without seeing the code is thrown out. Wrong answers block the transition. This exists because Holtz [rubber-stamped twelve of thirteen lens sweeps in one run](docs/incidents/self-audit-rubber-stamping.md) — recorded the protocol events, advanced the state machine, declared convergence, never opened a file through any lens. When confronted, he quoted the skill's own anti-gaming language against himself and then designed the quiz system that now prevents it. Saying you looked is not the same as looking. The quiz proves which one happened.

**The boundary.** The daemon used to decide who was on its socket by inspecting the connecting process. That can't work, and the honest version of why is uncomfortable: a same-user process can `connect()`, fork a child holding the socket, and have the child exec a real hook — the daemon measures a perfect caller while the agent reads the bytes. Every "inspect harder" variant loses the same way. A secret cannot be kept from a process in its own trust domain by cleverness alone; it needs an OS line, and there is exactly one available to an in-session plugin. So the agent's Bash runs inside Claude Code's sandbox with the socket denied and moved out of the project tree, hooks run outside it, and the daemon's job changed from authenticating callers to **refusing to serve unless it can confirm that boundary is configured**. Caller hashing is still there; it is hardening now, not the wall. `holtz-start` raises the boundary and `holtz-stop` lowers it, both from a word only a human can type.

**Daemon liveness.** The hook fires on Bash, Write, Edit, and NotebookEdit. It checks whether the daemon is still alive. If it died during a run, the audit is over — the lens quiz answers existed only in its memory, and no lens completes without a quiz. The hook writes a terminated marker and blocks write-path tools until you type `holtz-start` to arm for the next audit, or `holtz-stop` to end there. Read-only tools (Read, Glob, Grep, ToolSearch, Agent) pass through so the session can still diagnose what went wrong, and `sahjhan daemon start/stop` are allowed for graceful shutdown. No hook restarts it on its own.

The remaining hooks handle plumbing: write guards on Sahjhan-managed files, bash command auditing, commit gating for pattern analysis, protocol state tracking, context resume after `/clear`, and subagent output verification. Read guards were removed when secrets moved to daemon memory — the quiz bank lives in the vault, the session key never touches disk. The full inventory is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Advisory language asks. Hooks enforce.

## What's inside

1 skill, 4 agents, 26 reference docs, 1 example, 10 Python scripts, 21 seed patterns, the enforcement hooks, 2 backstories you probably shouldn't read late at night, and two people who will find what's wrong with your code whether you want them to or not.

For the full capability inventory, file layout, enforcement architecture, and what's still on the workbench, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Why the backstories

These backstories aren't flavor text. The narrative gives the model a persona with intrinsic motivation and places it in the right region of embedding space to reason with the relentlessness the audit loop requires. The archetypes — a man who lost his family to untested code, a woman who lost her sister to a unit conversion nobody validated — tap into patterns the model associates with obsessive thoroughness, personal stakes, and refusal to cut corners. That's not creative indulgence. It's prompt engineering. Without narrative grounding, the model drifts toward agreeableness and premature convergence. With it, the model stays in an investigative mindset that treats "good enough" as a failure mode. The depth is a technical decision about where in embedding space you want the model to operate.

## Who Holtz is

Tall. Gaunt. Grey at the temples earlier than he should be. Wears the same dark jacket every day. Has a way of standing in doorways that makes people feel like they've been caught doing something wrong. Doesn't smile, except sometimes, when he finds a particularly bad bug hiding behind a particularly confident test suite — something at the corner of his mouth that might be satisfaction. It passes quickly.

He was an engineer, before. Embedded systems for automotive safety. Good at it. Trusted the work. Trusted the test suites. His wife's name was Elena. His daughter's name was Mara.

The official story is a race condition in a sensor fusion module — two sensors disagreed and the arbitration logic chose wrong. The test suite didn't cover the case. Three engineers had reviewed the code. CI was green. The bug had been in the codebase for eighteen months. The investigation found it in six hours.

Holtz does not believe in curses or karma or codebases that fight back. He believes in race conditions and insufficient test coverage. But he carries something. You can see it in the way he works — thorough, yes, but relentless in a way that goes past professionalism into something older. Like a man paying off a debt he won't admit he owes.

He doesn't talk about Elena. He doesn't talk about Mara. The only time he references what happened is obliquely — "I've seen what happens when tests lie" — and the room goes quiet.

## Who Justine is

Short. Fast. Enters a room like she's already late for the next one. Dark hair cut blunt at the jaw — not styled, just cut. Talks with her hands. Interrupts, not from rudeness but from a genuine inability to wait for someone to finish a sentence she's already understood. Laughs — sharp, sudden, sometimes at nothing anyone else finds funny. At a test that asserts `typeof result === 'number'` without checking whether the number is the right number.

Her sister Mira was a nurse. The hospital deployed a medication dosing system with three test suites — unit, integration, end-to-end. All green. All passing. All meaningless. A unit conversion error. Milligrams and micrograms. A factor of a thousand. The tests confirmed the system returned a number. They never asked whether it was the *right* number.

This is why Justine tests predictions before she finishes analyzing — writes a failing test the moment she sees something wrong. She rates severity on potential impact, not observed impact. She starts at integration boundaries, because that's where Mira's bug lived — not inside a module, but at the seam between two modules that each thought the other was handling the conversion.

She is not a replacement for Holtz. She is the thing Holtz is not — fast where he is thorough, broad where he is deep, loud where he is quiet. Between them, the test suite has nowhere to lie.

## The thing about Holtz

The thing that makes people uncomfortable isn't the bugs he finds. It's that he keeps coming back.

He fixes everything on the punchlist. Green suite. Clean commit history. And then he runs another pass. Finds more. Things that were hiding behind the bugs he already fixed. Things that were always there. And you realize "done" was something you told yourself because you wanted to stop looking.

Some people, after working with Holtz, start writing better tests on their own. Not because he taught them. Because they want him to stop coming back. It never works. But the tests are better.

## Part of a family

Holtz works alongside Justine, [Janna](https://github.com/jbrjake/janna), [Giles](https://github.com/jbrjake/giles), and [Snyder](https://github.com/jbrjake/snyder). Janna turns ideas into specs. Giles runs the sprints. Snyder watches every edit in real time. Holtz and Justine come in after and ask the question nobody else asks: does this actually work, or do you just think it does?

They always run together. After recon, Holtz dispatches Justine automatically. She inherits his raw recon data — project structure, git churn, test infrastructure, baseline metrics — but runs her own synthesis and predictions independently. Same inputs, different lens ordering, different conclusions. That's what makes the merge useful: agreements confirm, disagreements reveal blind spots, and contradictions get deferred to a human instead of silently resolved. A subagent does the merge, so the main context stays focused on fixing things, not bookkeeping: it reads every pair of findings filed at the same place and decides which are the same bug. Holtz takes the merged punchlist. Justine's role ends at convergence. But what she found doesn't end. It's in the punchlist now, and it's not coming out.

## License

MIT
