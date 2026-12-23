---
id: ho-6psdjah
title: Make completing a lens run its gates
category: fixes
parent: ho-ws1mcvk
seq: 13
relates: [ho-jrx4g3e, ho-hf99yex]
verify: contains tests/test_lens_scoped_completion.py /def test_[a-z0-9_]*taught_command_runs_the_gates/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f1-completing-a-lens-runs-none-of-its-gates
status: open
created: 2026-12-23T18:06Z
handoff: | # 2026-12-23T18:07Z claude (e77145ab-711c-48e1-8f47-f93993ef61ca)
  First of the 28 defects the run 2 transcripts turned up, and the worst
  one: a
  lens can be marked complete with none of its gates checked.
  
  Proven, on 6fcd85e with the vendored 0.29.0 binary, in a scratch repo:
  
  sahjhan --config-dir <holtz>/enforcement init
  sahjhan --config-dir … transition run_start
  sahjhan --config-dir … set complete perspective component # exit 0
  
  Thirteen of those from `recon` give `perspective: 13/13`. The engine
  half is
  `cmd_set_complete` in sahjhan `src/cli/status.rs:295`; it goes from the
  member
  check to `record_event`.
  
  Put the choice in the body to the owner before code: teach the
  transition and
  have the Bash guard refuse the `set` form, or wait on the ask to
  sahjhan. My
  recommendation is the first. It needs nothing from sahjhan, and the ask
  then
  closes the same hole for other protocols.
  
  What the first route touches:
  
  - `skills/holtz/SKILL.md:145-146` and `phase-fix-loop.md:248-254`, plus
  the
  diagram at `:308`. `tests/test_contract_commands.py:296` holds the
  taught
  command, and `tests/test_convergence_diagram.py` the diagram.
  - The guard: `_bash_references_blocked_sahjhan` in
  `enforcement/hooks/_sahjhan_bootstrap.py`. `set` is on its allow list.
  `sahjhan event set_member_complete` writes the same row and needs the
  same
  answer.
  - The route after a lens. The transition goes to `perspective_clean`,
  and
  `lens_rotate` from there goes to `audit` and wants
  `completed_perspective`.
  Not checked: whether `audit` leads back to `fix_loop` for the next lens
  without repeating the merge. Walk it with the real binary before
  teaching it.
  
  Three siblings are the same kind of hole and are next by rank: a full
  green that
  hides a failing test (`PYTEST_ADDOPTS`), enforcement that stays off
  after a
  30-minute break, and the shell-write gate that ignores a subagent's own
  failing
  test.
  
  The tqdm transcripts expire around 2027-01-07. Anything still wanted
  from them
  has to be read before then. The index script is not kept; it was a
  scratch file.
---
The skill teaches `sahjhan set complete perspective <name>` (`SKILL.md:145`,
`phase-fix-loop.md:250`). It appends `set_member_complete` and evaluates no gate.
The quiz, two-iteration, CRITICAL/HIGH, full-suite, lint and violation gates are
on the transition of the same name, `transition "set complete perspective"
current_perspective=<lens>`. Reproduced on 6fcd85e: thirteen calls from `recon`
in a fresh repo give 13/13, exit 0.

The same command leaves the state in `fix_loop`, so the next taught step
(`transition lens_rotate`) fails, and so does `all_perspectives` at 13/13.
`lens_rotate` needs `perspective_clean`, takes an argument the text omits, and
leads to `audit`; check that route before teaching it.

Open, the owner's call: teach the transition and have the Bash guard refuse
`sahjhan set complete perspective`, or wait for sahjhan to gate it (the ask
beside this). `set_member_complete` can also be written with `sahjhan event`.

Done when a test takes the command the skill files teach, runs it with the real
binary on a run that has not met the lens gates, and finds it refused; and the
taught sequence walks from a clean lens to the next lens, and from the 13th to
`all_perspectives`.

## log
- 2026-12-23T18:06Z created
- 2026-12-23T18:07Z handoff by claude (e77145ab-711c-48e1-8f47-f93993ef61ca)
