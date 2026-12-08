# holtz v0.170.51

This release fixes what stopped the first real audit on v0.170.16. That run, against tqdm, reached the audit steps (6–8) and could never converge: it recorded 23 permanent protocol violations without writing anything outside sahjhan, and hit eight other failures on the way. This release also brings the convergence steps the skill teaches into line with what the gates check.

## parallel subagents can file findings without killing the run

On v0.170.16, sahjhan wrote a finding with no lock around it: load the ledger's seal, append, re-render three files, save the seal. The hooks' integrity check read the seal without a lock too. With ten audit subagents filing at once, the check caught renders half done and recorded each mismatch as tampering, and a protocol violation is permanent.

Holtz now pins sahjhan 0.29.0. Since 0.28.3, sahjhan holds one lock from a writer's first read of the seal to its last save, renders included, and makes the integrity check wait for it.

Steps 7 and 8 now teach what run 1's orchestrator worked out for itself: each audit subagent records its own findings with `sahjhan event finding` as it finds them, using its own block of finding IDs, and checks `findings.py list --all` first so a duplicate is reported as a corroboration.

## quiz answers stay out of the orchestrator's reach

On v0.170.16, the lens quiz could be read before it was asked. The hook that records every Bash command wrote each quiz-staging command into the ledger, question and answer included (71 answers on run 1), and the orchestrator could read the transcript of the subagent that wrote the quiz.

- A command that runs `quiz_stage.py` is recorded as `quiz_stage.py (arguments withheld; the quiz bank stays in the vault)`.
- `holtz-start` adds a rule to `.claude/settings.local.json` that denies reads of the project's subagent transcripts, to the file tools and to the sandboxed shell.
- When a subagent stops, the Bash output it spilled to disk is denied the same way.
- `holtz-stop` removes every rule it added and leaves yours alone.

## the Bash checks read a command the way bash does

Before a Bash command runs, holtz checks it for writes to protected paths, for sahjhan commands only you may run, for source writes the fix loop's TDD gate has to see, and for scripts run from outside the project. On v0.170.16 these checks cut a command line at operators without understanding quoting, nesting or redirections, so they were wrong in both directions. They now share one parser that handles bash's quoting (`$'…'` included), comments, heredocs, `$(…)`, backticks, subshells, groups and compound commands, and they check every command bash would run.

| command | v0.170.16 | v0.170.51 |
|---|---|---|
| `sed -n 1,5p a.toml; grep -n -i x src/*.py` | read as a write to `src/*.py`, refused in the fix loop | a read |
| `bash -c "echo x > src/a.py"`, `echo x>src/a.py`, `echo x &>src/a.py`, `F=src/a.py; echo x > $F`, `echo "$(echo x > src/a.py)"`, `sed -i 's/a/b/' src/a.py 2>/dev/null` | not seen as a write | seen; the TDD gate applies |
| `echo "$(sahjhan reseal --proof X)"`, `(sahjhan reseal --proof X)` | allowed | denied, like `sahjhan reseal` |
| `date >\| enforcement/x`, `echo "$(rm -rf enforcement/hooks)"` | allowed | denied |
| `python -W ignore x.py`, `node -r mod app.js`, `ruby -C ../elsewhere x.rb`, `ruby --backtrace-limit 5 x.rb` | took `ignore`, `mod`, `../elsewhere`, `5` for the script: refused as unreadable, or trusted if that word named a readable file while the real script ran unread | checks the script the interpreter runs |

## smaller fixes

- **`$CLAUDE_PLUGIN_ROOT` is set in the agent's shell.** On v0.170.16 it was empty there, so the skill's first command failed and the orchestrator exported it by hand. Holtz's SessionStart hook now exports it for the main agent and every subagent.
- **A turn can end while the orchestrator's background agents run.** The Stop hook blocked every turn end mid-audit, and a background agent only reports back once a turn ends, so run 1's orchestrator spent about 31 minutes in sleep loops. The hook now lets the turn end and says how many agents are still running.
- **Justine writes her summary to `docs/holtz/justine/JUSTINE-SUMMARY.md`.** Claude Code refuses a subagent's write to any file named `SUMMARY*.md` (or `REPORT`, `FINDINGS`, `ANALYSIS`), so she could not write `SUMMARY.md`.
- **Each Read, Edit, Write and Grep is recorded once.** Each was recorded twice, so the fix loop's edit-count warning and stall monitor fired at half their thresholds.
- **A notebook edit reaches the PostToolUse rules that filter on a path.**
- **A failed sahjhan call says how it failed.** "ENFORCEMENT DEGRADED" names whether the call timed out or could not start, and a tool event whose ledger write fails says so on stderr instead of vanishing.
- **The mid-audit denial of `sahjhan daemon stop` names `holtz-stop`**, the one way to stop the daemon, which also ends the audit.
- **STATUS.md names the project and the run.** On v0.170.16 its header read `**Project:** holtz v1.0.0` and `**Run:** ?` whatever was being audited. STATUS.md and SUMMARY.md now name the audited project, and every file rendered for a run (STATUS.md, PUNCHLIST.md, PUNCHLIST-ARCHIVE.md, DEFERRED.md, SUMMARY.md) names the run.
- **A misspelled lens can't be recorded.** On v0.170.16 every event that carries a lens (findings, lens sweeps, `iteration_complete` and the quiz events) took any string as its lens, and a row with a misspelled one matched no lens's completion gate. sahjhan now refuses a lens outside the 13 with exit 4 and lists them.
- **A run's ledger lands in the project from any directory.** On v0.170.16, `sahjhan ledger create --from run N` from a subdirectory created the run under that subdirectory, outside `docs/holtz`, where nothing sealed it. It now lands in `docs/holtz/runs/N`.

## the convergence steps match the gates

- **The final resweep can still send the run back.** It was taught after convergence was confirmed, when SUMMARY.md had already rendered and nothing it found could return to the fix loop. It now runs inside the final sweep, after the hardening batch and before `converge`, and anything it files goes back to the fix loop.
- **A refused `converge` goes back to the fix loop before ending the iteration.** The skill had it run `iteration_boundary` from a state that has no such transition.
- **Step 14 says when to record `iteration_complete`:** after a lens sweep's findings are fixed and the suite is green. Completing a lens takes two, at least 120 s apart, and the skill never said so; a run learned it from the refusal.
- The fix loop's diagram and the README's Convergence section describe the gates as they are.

## breaking changes

| | v0.170.16 | v0.170.51 |
|---|---|---|
| sahjhan | 0.28.2 | 0.29.0 |
| an event whose lens isn't one of the 13 | recorded | refused, exit 4 |
| Justine's summary | `docs/holtz/justine/SUMMARY.md` | `docs/holtz/justine/JUSTINE-SUMMARY.md` |
| Step 7–8 findings | two instructions: record each as found, or write a temp file for the orchestrator to merge | each subagent records its own with `sahjhan event finding` |
| `.claude/settings.local.json` during an audit | the sandbox block | the sandbox block, plus read denials for subagent transcripts and spilled output; `holtz-stop` removes them |
| a Bash source write in the fix loop with no failing test recorded | refused only in the forms the old scan saw | refused in every form in the table above too |
| final resweep | after `confirm_convergence` | inside the final sweep, before `converge` |

## upgrading

**Finish or abandon any audit in progress before you upgrade.** This release changes `trusted-callers.toml`, one of the files sahjhan seals when a run starts, so a run started on v0.170.16 can't continue on v0.170.51. Its ledger refuses with `integrity_error` naming that file, and the hooks quote the refusal.

## known gaps

- **No audit has run end to end on this release.** The one attempt on v0.170.16 is what this release fixes. Nothing has yet gone from recon through convergence, and nothing has completed a lens through the quiz path ([#73](https://github.com/jbrjake/holtz/issues/73)). Run reports are welcome.
- **A protocol violation is still permanent** ([#86](https://github.com/jbrjake/holtz/issues/86)). That includes one recorded because Claude Code killed a hook on its timeout partway through a ledger write.
- **The test and lint gates can still pass vacuously on non-Python projects** ([#83](https://github.com/jbrjake/holtz/issues/83)).
- **The sandbox probe has not run under a real Linux seccomp filter.** It's unit-tested on macOS by injecting the error.
- **The transcript and spill read rules, the background-agent exception and the plugin-root export were checked against the Claude Code builds installed here,** 2.1.312 through 2.1.327. Older builds are untested. One whose Stop event carries no `background_tasks` keeps the old behaviour: the hook blocks the turn end.

## getting it

```
/plugin marketplace add jbrjake/claude-plugin-marketplace
/plugin install holtz@jbrjake
```

Already installed: `claude plugin update holtz@jbrjake`, then restart Claude Code. The plugin downloads its pinned sahjhan binary (0.29.0) from sahjhan's GitHub releases on first use.

**Full Changelog**: https://github.com/jbrjake/holtz/compare/v0.170.16...v0.170.51
