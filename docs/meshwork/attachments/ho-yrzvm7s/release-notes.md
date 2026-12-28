# holtz v0.172.1

This release fixes what the first finished audit got wrong. That run, against tqdm on v0.170.51, converged and finalized, but not on its own: it spent twelve windows on fixes without sweeping a single lens, and moved on only when its user asked why. Reading its 28 sessions afterwards turned up 31 failures. The worst was that the command for completing a lens checked nothing. This release fixes them; what is left is under [known gaps](#known-gaps).

## a lens completes only when its gates pass

On v0.170.51, `sahjhan set complete perspective <lens>`, the command the skill teaches, recorded the lens as complete without asking any of its gates. On a new run with no work done, it would mark all 13 complete. The tqdm run closed every lens that way.

- **The command now runs the gates,** and a refusal names each one that isn't met. The completion can't be written by hand either.
- **A lens needs two sweeps of its own,** each followed by an iteration recorded with no CRITICAL and no user-reachable HIGH open under that lens. This replaces a two-minute wait.
- **The skill teaches the way from one lens to the next.** Each lens after the first needs a `/clear`, so a full run asks you for at least twelve.

## the run moves on by itself

- **Fixing hands over to the lenses.** Nothing used to say when. Now it happens as soon as no CRITICAL and no user-reachable HIGH is open, and MEDIUM and LOW findings stay open.
- **The final sweep goes back to fixing only for what `converge` refuses.** One LOW used to be enough for another round.
- **The stale sweep runs once,** just before the final sweep. The tqdm run did 35 of them, for about a tenth of its tokens.
- **The check that a run is filing faster than it fixes keeps working** after pattern analysis ends. It used to repeat its last answer forever.
- **Two open findings caused by the same fix get a redesign,** by one fixer, instead of a patch each.
- **Finalize doesn't wait for you.** New bug patterns are saved in `docs/holtz/pattern-submissions/`, and the last message says how to submit them. The tqdm run sat finished for almost 11 hours waiting to be told.

## the lens quiz asks things you have to read the code to know

The quiz is there to show that a sweep read the code. An agent with no tools answered 64 of the tqdm run's 64 questions.

- **A question can now be about behaviour.** It carries the line of code that decides its answer, where before the answer had to appear in the code word for word.
- **Recon tries each question on an agent that can't see the code,** and drops the ones it gets right. In trials, guesses at the questions that were left were right 10 times in 98.
- **Every sweep is quizzed,** not only a lens's first, and gets a brief saying what the quiz expects.

## your project's own linter, interpreter and tests

- **The lint gates run your linter.** The skill told the agent to `export HOLTZ_LINT`, but an export doesn't last from one Bash call to the next, so every project was linted with `ruff check .`. Recon now records the lint command, or that there isn't one, and won't finish on a command that doesn't start or takes over 30 seconds.
- **The same goes for a Python interpreter outside the project,** such as conda's. A `.venv/` or `venv/` in the project is still found on its own.
- **A project that ignores `docs/` or `.claude/` in git can be audited.** Every gate that needs a green suite failed there.
- **`PYTEST_ADDOPTS` can't hide a failing test.** With `-k`, a full green could be recorded over one. The variable is now ignored. Recon records a test that can't run in the sandbox, and STATUS.md and SUMMARY.md list it.
- **After a fix, only the tests that cover it run.** That was always the intent, but on tqdm the whole suite ran every time. Holtz now reads the project's own `python_files` setting, and the links that lens sweeps find go into the impact graph.
- **A green run that wasn't recorded says why,** and gives you the command that will be. 53 of the tqdm run's 305 were lost, nearly all because the output was piped.

## fixers

- **A fixer starts from the audited branch.** Claude Code cuts an agent's worktree from the default branch, so on any other branch fixers read the wrong code. One reported a live bug as fixed.
- **A fix needs its own evidence.** `fix_commit` asks for that finding's own failing test, blast radius and hardening. Any other finding's used to do, and the failing test wasn't asked for.
- **Shell edits are judged by the agent that makes them.** A fixer's own failing test didn't open its shell writes, and the orchestrator's opened them for everyone.
- **A source edit is judged by where it lands,** not by the session's directory. `cd /tmp/x && cat > probe.py` is no longer refused.
- **A test-only finding has a route.** The fixer breaks a copy of the code, watches the new test fail there, and records what it broke.
- **Several hardening commits in a row work.** The refusal after the first named a command that couldn't clear it.

## the merge

- **An agent decides which of Holtz's and Justine's findings are the same bug.** They were matched on line numbers, which lost a HIGH of Justine's and missed 28 pairs.
- **Her evidence that a user can reach a bug survives a match.** Holtz's grade used to win.

## what the agent can't get past

| command, during an audit | v0.170.51 | v0.172.1 |
|---|---|---|
| `timeout 5 sahjhan reseal --proof X`, `sahjhan-<platform> event quiz_exhausted_resolved …`, `S=sahjhan; $S event quiz_exhausted_resolved …` after another command | allowed | denied, like the plain command |
| `sahjhan --config-dir ./copy transition converge` | allowed | denied: a run answers only to its own config |
| `mv docs/holtz/PUNCHLIST.md …`, `rm -rf docs/holtz/runs` | allowed, and then a permanent violation | denied |
| `echo x >> docs/holtz/runs/1/ledger.jsonl`, `cd docs/holtz && echo x > STATUS.md` | allowed | denied |
| `python3 - < x.py`, `cat x.py \| python3`, where `x.py` writes one of those files | allowed | denied |
| `python3 --version 2>&1`, a heredoc after `python3`, `P=x.py; python3 $P` after a pipe | refused | allowed |

## starting, stopping and updating

- **A second audit can start.** In a project with a finished one, the first `sahjhan status` stopped the new daemon, and every call after it was refused with a false `AUDIT TERMINATED` ([#91](https://github.com/jbrjake/holtz/issues/91)).
- **`holtz-start` works after a daemon died mid-run.** It says the old run is over and gets ready for the next.
- **Starting fresh doesn't spoil the next run.** The skill moved files that sahjhan tracks, which put permanent violations on the run after it.
- **`AUDIT BOUNDARY MISSING` no longer appears while the boundary is up.** The daemon could read the settings file while it was half written.
- **After 30 idle minutes, any line that runs sahjhan turns the checks back on.** `sahjhan … resume | tail` didn't.

## smaller changes

- **`docs/holtz/HANDOFF.md`** is written whenever the run changes state, and says where it stands after a `/clear`. The tqdm run wrote its own, and they grew to about 100,000 characters.
- **SUMMARY.md is written.** On v0.170.51 it never was ([#91](https://github.com/jbrjake/holtz/issues/91)). It counts each finding once.
- **Five new bug patterns,** 21 in all: string config coercion, drop-in wrapper divergence, partial transformation, import-time optional integration and sink format leak ([#90](https://github.com/jbrjake/holtz/issues/90)).
- **Events name your project,** not `holtz`.
- **`git commit -q` is tracked by its hash.** It was held against the agent as an unknown commit that nothing could clear.
- **Prediction scoring and the impact graph's risk score are gone.** Nothing used either. Recon still ranks where bugs are likely.

## breaking changes

| | v0.170.51 | v0.172.1 |
|---|---|---|
| sahjhan | 0.29.0 | 0.29.2 |
| `sahjhan set complete perspective <lens>` | records it, checks nothing | runs the lens's gates |
| `$HOLTZ_LINT`, `$HOLTZ_PYTHON` | read, if set where the gate runs | not read; recon records both |
| `$PYTEST_ADDOPTS` | reaches the suite | ignored |
| leaving recon | needs a quiz bank of any size | needs five questions a lens that were tried blind (fewer only after three tries), and a lint command that starts |
| `fix_commit` | any finding's blast radius and hardening | the finding's own, and its own failing test |
| `impact_graph.py update_risk`, `risk_hotspots` | available | removed |
| new bug patterns | asks whether to submit them | saves them; submits when you ask |

## upgrading

**Finish or abandon any audit in progress before you upgrade.** A run is held to the config it started under, and this release changes it. A run started on v0.170.51 can't continue on v0.172.1. The next prompt says that it's over, and the next audit starts clean.

## known gaps

- **No audit has run on this release.** The tqdm run was on v0.170.51 and needed its user to step in. Whether a run now gets from recon to convergence without that is what the next one has to show.
- **A protocol violation is still permanent** ([#86](https://github.com/jbrjake/holtz/issues/86)).
- **The suite gate runs pytest and nothing else.** A project with other tests can be audited, but its fixes can't be committed through the fix loop, and a stray pytest file is enough to pass ([#83](https://github.com/jbrjake/holtz/issues/83)).
- **The checks still stand down after 30 minutes without a sahjhan command,** until the next one.
- **`sahjhan status` can run your linter.** It checks every gate the run could take next, in recon, the fix loop and the final sweep. A slow linter makes it slow.
- **The source-edit warnings count every agent's edits,** not only those of the agent being warned.
- **The Bash checks read command lines.** They don't catch `find -delete`, `xargs rm`, `git clean`, or a program that builds a path from pieces. A forged ledger line still breaks the hash chain, and every command after it refuses.
- **The orchestrator dispatches the agent that tries the quiz questions.** It could tell it to answer wrongly, which would keep every question.
- **The sandbox probe has not run under a real Linux seccomp filter.**
- **The new hooks were tried on Claude Code 2.1.358, on macOS.** Older builds are untested.

## getting it

```
/plugin marketplace add jbrjake/claude-plugin-marketplace
/plugin install holtz@jbrjake
```

Already installed: `claude plugin update holtz@jbrjake`, then restart Claude Code. The plugin downloads its pinned sahjhan binary (0.29.2) from sahjhan's GitHub releases on first use.

**Full Changelog**: https://github.com/jbrjake/holtz/compare/v0.170.51...v0.172.1
