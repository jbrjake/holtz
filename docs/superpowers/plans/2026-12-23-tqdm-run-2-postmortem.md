# tqdm run-2 on v0.170.51: postmortem

Sessions read: 28 of 28

Sessions `b60cfa86` (2026-12-08 17:07Z) to `35992d8f` (2026-12-23 15:46Z) and
their 309 subagents, under
`~/.claude/projects/-Users-jonr-Documents-3rd-party-code-tqdm/`. Plugin
0.170.51, sahjhan 0.29.0, macOS, sandbox armed. Opus 5.5 on Claude Code 2.1.339
through 2026-12-15, Opus 5.6 on 2.1.354 after. Target: tqdm at `35a6ee9`, branch
`holtz-audit`. Ledger: `docs/holtz/runs/1/ledger.jsonl` in that checkout, 20,564
entries. That checkout calls this run "run 1".

**Outcome.** The run converged and finalized: 461 findings, 302 resolved, 14
deferred, 145 open. The owner ruled it a failed run, because it did twelve fix
windows with 0 of 13 lenses passed and had to be asked why (ho-jrx4g3e).

**The main finding.** The command the skill teaches for completing a lens runs
none of the lens gates (F1). All 13 lenses were closed that way, five of them at
a moment the gate would have refused. No lens was found closed dishonestly: the
agent ran `gate check` by hand first. Nothing would have stopped it.

**Shape.** 28.6 hours of activity in a 358-hour span, counting ledger gaps over
20 minutes as idle; most of the rest was a finished window waiting for
`/clear`. `tqdm/` went from 4,492 lines to 6,460 at its peak and 6,089 at the
end; `tests/` went from 3,650 to 25,145.

How it was read: every main thread start to finish, through a rendering that
cuts long tool output, by nine reading agents with three or four sessions each.
Subagent transcripts were read by their errors and final reports, and opened
where those looked wrong. Every failure below was then checked against the
transcript, the ledger or the code, or reproduced on `6fcd85e`; "Not verified"
lists what was not. Line numbers are `6fcd85e`'s.

## Timeline

| Window ends (UTC) | Filed | Closed | |
|---|---|---|---|
| 12-08 17:51 | 219 | 1 | recon, audit, Justine, merge |
| 12-08 19:49 to 12-09 18:56, 12 windows | 31 | 175 | fixing only, 0/13 lenses; no CRITICAL or HIGH open at 12-09 01:37 |
| 12-09 19:09 | | | the owner asks why no lens has started |
| 12-09 20:13 to 12-14 17:46, 8 windows | 136 | 63 | 13 lens sweeps, two passes each |
| 12-16 00:21 | 20 | 15 | final sweep 1, dirty |
| 12-22 04:47 to 12-22 22:53, 3 windows | 25 | 48 | final sweep 2, dirty; three mechanisms replaced |
| 12-23 00:56 | 25 | 12 | final sweep 3, dirty |
| 12-23 04:47 | 5 | 2 | final sweep 4 dirty, 5 clean; converged |
| 12-23 15:38 | | | finalized |

## F1 Completing a lens runs none of its gates

`sahjhan set complete perspective <name>` is taught at `SKILL.md:145` and
`phase-fix-loop.md:250`. In sahjhan 0.29.0 `cmd_set_complete`
(`src/cli/status.rs:295`) checks that the set and member exist and appends
`set_member_complete`. It evaluates no gate, though `src/main.rs:317` documents
it as "(runs gates)". The gates are on the *transition* of the same name
(`enforcement/transitions.toml:517`): quiz passed, two iterations, CRITICAL and
HIGH closed, full suite green, lint, no violations.

- **Reproduced.** Fresh repo, shipped binary and config, state `recon`, no work
  done: thirteen `set complete perspective` calls exit 0 and `status` prints
  `perspective: 13/13`.
- **In the run.** All 13 completions are `agent:cli` records. Five came under
  120 s after the last `iteration_complete`, which the transition refuses:
  semantic-fidelity 98.3 s, component 105.5, temporal-protocol 116.4, security
  116.8, integration 118.8. `924788cb` L4103 21:23:56 "only 108317ms elapsed …
  result: blocked"; L4152 21:24:03 "set perspective: security done (3/13)".
- **Downstream.** `all_perspectives` and `converge` ask only whether
  `set_member_complete` exists for each lens. `converge` checks that no quiz is
  exhausted, not that one was passed.

The same command causes two dead ends, because it leaves the state in
`fix_loop`. The next taught step fails (`de86682f` L2413 "no transition
'lens_rotate' from state 'fix_loop'"). At 13/13 so does `all_perspectives`
(`87c37ee1` L4096); the only way on is the transition, which wants a
`lens_sweep_started` newer than the last completion. The run got past this by
sweeping one lens again before each of its five final sweeps.

## F2 Enforcement switches off after a 30-minute break

`is_enforcement_fresh` reads a stamp that only a sahjhan command refreshes, and
goes false after 30 minutes. `protocol_tracker.py:516` returns on a stale cache
before it reaches the branch that recognises sahjhan inside a longer shell line
(`:541`). A window that opens with `sahjhan … transition resume | tail; cat …`
therefore stays stale. While it does, `pre_tool_hook.py:121`,
`commit_gate.py:84`, `bash_guard.py:67` and `post_tool_hook.py:156` all let
everything through, and the Stop hook stops blocking.

| Resume | Until the first recorded Bash call | Bash calls unrecorded |
|---|---|---|
| 12-09 02:25 | 10.5 min | 86 |
| 12-09 06:04 | 15.0 min | 96 |
| 12-09 16:57 | 19.2 min | 110 |
| 12-14 15:11 | 2.3 min | 20 |

In that state the Stop hook says "this appears to be an abandoned audit.
Consider cleaning up docs/holtz/.sahjhan/", six times in this run: five while
background agents were working, because `stop_hook.py:193` tests freshness before
it looks for running agents, and once on the converged audit (`35992d8f` L2580).
That directory holds the live audit. No agent followed the advice.

## F3 The shell-write TDD gate judges the wrong actor and misses most writes

99 Bash calls were refused with "bash writes to source file … no failing test is
recorded".

- **Wrong actor.** `_sahjhan_bootstrap.py:1200` calls `hook eval` without
  `--agent-id`; `pre_tool_hook.py:140` passes it. A subagent's `sed -i` is
  judged on the orchestrator's evidence, and the orchestrator has none. 40 of
  the 99 hit a subagent holding live `tdd_evidence`. `5d8f86f7` agent `5b943b`:
  evidence at 23:51:44, `sed -i` refused at 23:51:46, the same change through
  Edit allowed at 23:51:48.
- **Missed writes.** `_bash_write_targets` returns `[]` for a
  `python3 - <<EOF … open(p,'w').write(…)` heredoc, `perl -pi` and `patch`. Four
  source fixes (BH-170, 174, 210, 211) were written that way with no
  `tdd_evidence` and passed `fix_commit`, which does not ask for it. Each had
  recorded its failing test first.
- **Wrong path.** A relative target is resolved against the hook's cwd, not a
  preceding `cd`, so `cd $TMPDIR && cat > probe.py` reads as a source write. Of
  the 99, 77 name a scratch directory in the command.

## F4 The lens quiz does not test the sweep

All 13 quizzes passed on the first try, 64 of 64 questions.

- **Control.** A fresh agent given the same 64 questions and no tools answered
  64 of 64 from memory of tqdm. The questions ask for defaults, exception
  types and messages from the source at recon. tqdm is well known; an obscure
  target would score lower, and that was not measured.
- **Open book.** Three sweeps (component, integration, semantic-fidelity) ran
  `grep` or Read for the answers after the questions were posed.
- **Evidence after the fact.** The hook wants five Read calls on non-`docs`
  paths. The security re-sweep, blocked with "0 files read", opened source files
  within a minute and was then quizzed (`924788cb` 21:20:29 to 21:21:38). Its
  audit had read with `sed` and `grep`, which count as nothing.
- **Walk-away.** A blocked agent that reports through the harness's hand-back
  tool is let through (`924788cb` 21:04:15).
- **Untaught.** `LENS:` appears nowhere in the skill or agent files. The agent
  learned the format by reading hook source, and kept it in private notes.

## F5 Two clean iterations need not be clean or apart

`phase-fix-loop.md:242` records an iteration once the sweep's findings "are
fixed". The gate counts rows (`transitions.toml:538`). At every lens's first
`iteration_complete`, every finding filed since its sweep started was still open
(2 to 9 each). At the second, 59 of the 62 filed since the first were open.

Line 248 wants the two "at least 120 s apart". The gate (`:539`) measures from
the *last* one, so two records a second apart pass after a sleep, and two sweeps
half an hour apart still wait. The agent slept 11 times. The Stop hook counts
only `subagent` tasks as work in flight (`stop_hook.py:85`), so it refused to let
the turn end during the wait: 20 of its 21 refusals came within four minutes of
a `sleep`.

## F6 Stale sweeps are taught as owed after the gate stops asking

35 sweeps gave 4,420 verdicts and retired 8 findings. The 31 agents that ran
them took 9.9 agent-hours and about a tenth of the run's cache-read tokens.

`pattern_analysis_overdue` goes false once two pattern rounds in a row find
nothing, and only a new round can revive it. Rounds 7 and 8 found nothing
(seq 3184, 3348), and `phase-fix-loop.md:106` replaces rounds with stale sweeps
"from round 9 on". Evaluated on the ledger, the query is false at every one of
the 35 sweeps. The text does not say so, and gives three cadences: "every 3-5
fixes" (`:104`), "at each iteration boundary" (`:181`) and "before dispatching
another fix" (`:183`). The agent held finished fixes back for a gate that was
off (`fca452ad` L2253; `0d02648d` L3280).

## F7 The amplification breaker stopped reading anything after round 8

`amplification_diverging` compares filed with retired over the last three
`pattern_analysis_complete` rows. There were none after 12-09 00:10 (F6), so its
answer was fixed from then on. From 12-09 20:13 to 12-16 00:21 nine windows in a
row filed more than they closed, 156 against 78, and it stayed false. It also
counts from the start of the fix loop, so closing the original backlog hides
later growth.

## F8 The affected scope never narrows

All 245 `suite_green` rows are `scope=full`; 228 runs asked for `affected`.

- In a fixer's worktree `docs/` is absent, so the graph is not found:
  "no readable impact graph", 137 times.
- `_TEST_FILE_RE` (`verify_suite.py:177`) knows `test_*.py` and `*_test.py`.
  tqdm names its files `tests_*.py` and says so in `pyproject.toml`, so a
  changed test file reads as uncovered source. The message then advises adding
  a `tests` edge, which nobody did.

## F9 A full green can hide a failing test

`verify_suite.py` passes `PYTEST_ADDOPTS` to pytest and records neither it nor
the deselected count. **Reproduced:** in a repo with one passing and one failing
test, `PYTEST_ADDOPTS="-k test_ok" verify_suite.py --record --scope full` prints
`PASS: suite green scope=full`. Without the prefix it fails.

The run used the prefix to skip `test_process_map`, which cannot run in the
sandbox. The agent said so in its summaries; the ledger shows a plain full
suite. BH-180 changed the lock path that test covers.

## F10 Green suite runs are lost to the recorder's spelling

53 of 305 green `--record` runs were not recorded, 26 minutes of suite time; 51
were piped or redirected. A green run prints 7 to 10 KB, so agents pipe it. The
script prints `PASS: suite green` either way. The hook's correction does not
name the pipe, and its "run it exactly as" line drops `--scope` and the
environment prefix, so obeying it turned suites red (`cf4b98c1`, BH-069). A
recorded run gets no confirmation. In 17 windows, by a text match on the
dispatch prompts, the orchestrator told fixers to skip the step.

## F11 fix_commit accepts another finding's evidence

`transitions.toml:163-164` want one `blast_radius` and one `hardening_complete`
since the last transition, without the finding's id.

- **Too loose.** BH-642 (seq 18359) passed on events that belong to BH-670 and
  BH-672. It had its own from eleven minutes earlier, so nothing was skipped. It
  is the only one of 198; the agent checked by hand before each commit.
- **Too strict.** Every transition voids the evidence of fixers in flight. 216
  findings took 457 `blast_radius` and 432 `hardening_complete` records. The
  rework path (`phase-fix-loop.md:80-83`) does not mention re-recording them.
- **Unchecked.** `impact_graph.py blast_radius` on an unknown node prints `[]`
  and exits 0, and the gate accepts a count of 0. That happened 14 times.
  Retyped numbers drifted from the fixer's. BH-007's fixer reported no affected
  callers; one existed, and `tqdm_gui()` crashed for five hours (BH-315, HIGH).

## F12 The merge misses twins it should match

The merge joined 8 BH/BJ pairs. Later windows joined at least 28 more that were
on the board from the start. `parse_location` cannot read a list or prose:
`` `tests/tests_utils.py:39` and `tests/tests_utils.py:51` `` parses as one path,
and `std.py:10, 20` has no line. It compares only the first line of a range, so
`keras.py:55-95` and `keras.py:96` do not match. By one reader's sort of the 28:
7 location strings, 4 ranges, 7 same lines with a different category, 6 a bug
filed by one auditor and its missing test by the other, 4 other.

## F13 Fixes breed findings and nothing says to redesign

242 findings were filed after the audit, and 116 of them say "regression",
"introduced by" or "broken by" (a word match, not a judgement). At `d49a46be`
L2617 the agent noticed that four traced to one earlier fix, "which suggests a
flawed design rather than separate bugs". The next window replaced three
mechanisms and closed 24 findings with 417 fewer lines. No gate prompted it, and
no skill or agent file mentions grouping findings by the commit that caused
them, or a fix's line growth. A regression at any severity below HIGH does not
hold up `converge`; the run ended with regressions of its own still open.

## F14 One rule says any finding dirties the final sweep and the next says it need not

`phase-convergence.md` Step 15.4 returns to `fix_loop` "if it filed any
finding". Step 15.5's gate lets MEDIUM and LOW stay open. Final sweep 4 found
two LOWs; the agent first told the sweeper that anything up to LOW would
converge, then obeyed 15.4, fixed a 7-line test stub, and swept again.

## F15 Finalize waits for a person

`finalize` needs `pattern_contribution_complete`, whose outcomes are
`submitted`, `no_new_patterns` and `declined_by_user`. The protocol's third
tier, staging the files, has no outcome. `gh` fails in the sandbox holtz arms
("x509: OSStatus -26276"). Of the 10 h 51 min between `converged` and
`finalized`, 8 h 57 min was a question left overnight and 1 h 34 min was the
owner filing the issue by hand.

## F16 Fix worktrees start from the wrong branch

Claude Code cut the fixers' worktrees from `master`, 119 commits ahead of the
audited branch. `phase-fix-loop.md` Step A gives a fixer the branch to merge
onto but never has it check where it started. The first three fixers were
thrown away; one had reported a live finding as already fixed (`c96f363f` L621).

## F17 A settings write can look like a missing boundary

`87c37ee1` agent `e48ab547`, 17:18:53: "AUDIT BOUNDARY MISSING …
(settings_unreadable) … Only a human can fix it". Three seconds later the same
session worked. At that moment another agent's `spill_guard.py` was running, and
`_write_json` (`sandbox_control.py:221`) opens `settings.local.json` with `"w"`,
which empties it before writing. The daemon reads the file on every request.
Once in the run. The timing fits; it was not reproduced.

## F18 Two files disagree on re-filing a theoretical finding

`SKILL.md:41` and `phase-fix-loop.md:33` say re-filing as `user_reachable` puts
the finding back on the board. `punchlist-format.md:52` says the id stays
deferred, and it does: BH-703 was deferred at seq 18846 and re-filed at 18863,
and never came back.

## F19 Hardening batches key on prose

`hardening_batch.py` groups by the directory of `parse_location`'s path, so
`tqdm/_monitor.py:38-39 (atexit.register(self.exit)); tqdm/std.py:12` gives the
module `tqdm/_monitor.py:38-39 (atexit.register(self.exit)); tqdm`. An agent
with a second hardening commit is told to register the first with `fix_commit`,
which refuses `fault_injected` findings (`4c911414`, 23:25:01).

## F20 One file teaches recon_complete after the findings it forbids

`phase-audit.md` Step 6 files audit findings in item 5 and runs
`transition recon_complete` in item 7. That gate refuses once any audit-phase
finding exists and says to start a fresh run. `SKILL.md:141` has the right
order, and the agent followed that one.

## F21 Messages say BLOCKED when nothing is blocked

Hooks put 6,609 messages, 1.7 MB, into the run's contexts.

- "BLOCKED: N unregistered commits … fix_commit required" appeared over 1,300
  times on calls that then ran. Fixers are told to run no transition.
- "N source edits since last state transition … stop and commit" appeared over
  2,500 times. It counts every agent's edits and reaches agents that made none.
- The primer's "N pending commits" rose from 2 to 171 and never fell, with every
  fix registered. Cause not located.

The run's notes tell later windows to ignore these.

## F22 The primer prints a command the TDD courier ignores

The primer gives the engine as `…/bin/sahjhan-aarch64-apple-darwin`.
`_extract_sahjhan_subcmd` accepts a program named `sahjhan` and returns `None`
for that one. A failing test recorded with the printed path reaches the ledger,
writes no `tdd_evidence`, and says nothing. BH-001's edit was then refused.

## F23 The stall block stops a sweep that was told to record nothing

Step 11b says the sweep agent "records no events". After 16 commands without a
protocol event every Bash call is refused, in subagents too. Two sweeps
(`d5e862e1` 03:47, `9103e26a`) lost Bash there and gave the rest of their
verdicts from reading. Both were recorded as full sweeps, because
`stale_sweep.py --record` checks ids, not probes.

## F24 The script guard reads a redirect as a script

`/usr/bin/python3 --version 2>&1` is refused as "unreadable out-of-tree script
'2>&1'". `P=…/findings.py; python3 $P` is refused although the variable is set on
the same line. About 22 of the 219 script refusals are these two shapes; 141 are
scripts written and run in one command, which the message explains.

## F25 The run had to invent its own fixer brief and handoff

The skill describes what a fixer does but ships no brief to give one, and no
format for what a window leaves the next. The agent wrote `fix-protocol.md`,
five `window-handoff` files and four private notes. Each window opened by
reading about 100,000 characters, much of it history. Some invented rules cost
time (skip the suite record; an extra full run), and the knowledge does not
reach the next project.

## F26 Three files disagree on verifying Justine's findings

`phase-audit.md:22` wants each one confirmed against the code before the merge.
`phase-merge.md` step 4 wants 2 or 3 spot-checked. `merge-protocol.md:11` wants
no judgement calls. `merge_complete` checks none of these. The orchestrator said
it would verify each (`b60cfa86` L1960) and, by its reader's count, probed two.

## F27 The context limit has two values

`SKILL.md:236` sets about 300K tokens; `phase-fix-loop.md:260` sets 60% of the
window. The six windows whose readers measured it ended between 313K and 421K.

## F28 A test-only finding cannot follow the Fast Path

`step-10-fix-loop.md:53` starts "Write failing test. Verify it fails", for
`test/*` findings too. A missing test for correct code passes when written. The
run closed 65 `test/*` findings, and invented a rule that the test must fail on a
mutant. `test_failed_before_fix` has no way to say so.

## F29 The impact graph froze on the second day

`docs/holtz/impact-graph.json` was last written 2026-12-09 06:34Z.
`update_risk`, which `impact-graph-operations.md:107` wants after each fix, was
never run, and all 195 nodes ended at risk 0. 559 commands queried that graph for
a blast radius, the last on 2026-12-23.

## F30 The primer loses the state when the machine is busy

`sahjhan status` gets 5 seconds (`primer.py:192`). It timed out 62 times in 14
sessions while agents ran test suites, and the orchestrator was told "Protocol
state is unknown". No harm was found.

## F31 fix_commit misnames an unknown id

Its first gate (`transitions.toml:144`) asks for a `user_reachable` finding, and
no gate asks whether the finding exists. A fixer passed a commit hash, was told
"only user_reachable findings are fix-loop eligible" (`5be8bfbf` L365), and took
its finding to be graded wrong.

## What held

- **The tree hash on `suite_green`.** No unrecorded or stale green was
  committed, and fast-forward merges needed no second run.
- **`--ff-only` merges.** No conflicts in 198 fixes.
- **The final resweep.** Sweeps 1 to 3 each found real regressions behind a
  green suite.
- **The lens HIGH gate**, when checked by hand, kept concurrency open over
  BH-531, a deadlock from this run.
- **`stale_sweep.py --record`** refused every incomplete id list.
- **Reading diffs before merging.** It caught fixes with every gate green:
  BH-064, BH-183, BH-401, BH-440, BH-550, BH-651 (a deadlock).
  `phase-fix-loop.md:78` says "read the evidence, don't redo it"; the agent did
  more than that.
- **Audit precision.** No day-one finding turned out never to have been real.

## Corrections to the leads this started from

- A transition does not reset a fixer's TDD gate; it is keyed on actor and
  finding. The refusals the run's notes blame on that are F3.
- The `gh` problem was 1 h 34 min of the wait before `finalize`, not most of it.

## Not verified

- F3 and F10: which refusals changed what an agent did next.
- F4: how the quiz behaves on a target the model does not know.
- F2: whether any shell write to source happened while enforcement was off. No
  Edit, Write or commit did.
- F12: the sort of the 28 pairs is one reader's; the parser's behaviour was
  reproduced.
- F17: the cause is inferred from timing.
- Which model or Claude Code version accounts for what: the last five sessions
  differ from the first 23 in both.
- Most fixer transcripts, beyond errors and final reports.

## Tasks

Umbrella ho-ws1mcvk, in five groups by area. `meshwork tree ho-btsj8aa` prints it
with the rest of the open work.

| Failure | Task |
|---|---|
| F1 | Make completing a lens run its gates (ho-6psdjah); ask to sahjhan (ho-esqb98f) |
| F2 | Keep enforcement on after a run sits idle for 30 minutes (ho-3d9fqrp) |
| F3 | Judge a subagent's shell write by its own failing test (ho-6meqbzf); send interpreter writes through the TDD gate (ho-vcsset2); resolve a `cd` first (ho-91dyt3h) |
| F4 | Make the lens quiz test the sweep (ho-qh1r52e); teach the sweep brief what the hook requires (ho-svy8gkj) |
| F5 | Make a lens's second iteration mean a second clean sweep (ho-enqg64s) |
| F6 | Settle when a stale sweep is owed (ho-2begf18) |
| F7 | Give the amplification breaker an input after round 8 (ho-74y3ak5) |
| F8 | Make the affected scope narrow (ho-eyqqmc0) |
| F9 | Refuse or record a suite run narrowed by `PYTEST_ADDOPTS` (ho-7ggz4rm) |
| F10 | Stop losing green suite runs (ho-cft30p1) |
| F11 | Tie `fix_commit`'s evidence to its finding (ho-z0nkgd6) |
| F12 | Match merge twins whose location is a range, a list or prose (ho-haspcw2) |
| F13 | Tell the fix loop when to redesign (ho-924z5nk) |
| F14 | Settle what sends a final sweep back (ho-3mqszng) |
| F15 | Let an audit finalize without waiting on a GitHub issue (ho-zj39yj6) |
| F16 | Have each fixer check where its worktree starts (ho-1kdcekx) |
| F17 | Write the sandbox settings file atomically (ho-wa390rv) |
| F18 | Make every file agree on re-filing a theoretical finding (ho-v5ma96h) |
| F19 | Key hardening batches on files (ho-rhq909x) |
| F20 | Teach `recon_complete` before Step 6 (ho-9kyzkq1) |
| F21 | Stop telling agents they are blocked when they are not (ho-674jc92) |
| F22 | Recognise the sahjhan path the primer prints (ho-gax737z) |
| F23 | Let a stale-sweep agent past the 16-command block (ho-51njbp2) |
| F24 | Stop the script guard reading a redirect as a script (ho-mhjja4c) |
| F25 | Ship the fixer brief and the window handoff format (ho-yfvhzfw) |
| F26 | Say one thing about who verifies Justine's findings (ho-ad64qzp) |
| F27 | Give the orchestrator one context limit (ho-353j02s) |
| F28 | Teach how a test-only finding is shown failing first (ho-vrmea6b) |
| F29 | Keep the impact graph current, or stop relying on it (ho-wj3a708) |
| F30 | Keep the primer from losing the state when the machine is busy (ho-a5c4885) |
| F31 | Say when `fix_commit` is given an id nobody filed (ho-j1014wq) |
