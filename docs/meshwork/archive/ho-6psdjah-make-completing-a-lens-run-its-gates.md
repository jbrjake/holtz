---
id: ho-6psdjah
title: Make completing a lens run its gates
category: fixes
parent: ho-07tawnn
seq: 13
relates: [ho-jrx4g3e, ho-hf99yex]
verify: contains tests/test_lens_scoped_completion.py /def test_[a-z0-9_]*taught_command_runs_the_gates/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f1-completing-a-lens-runs-none-of-its-gates
status: done
created: 2026-12-23T18:06Z
needs: [ho-027dsm5]
---

The skill teaches `sahjhan set complete perspective <name>` (`SKILL.md:145`,
`phase-fix-loop.md:250`). It appends `set_member_complete` and evaluates no gate.
The quiz, two-iteration, CRITICAL/HIGH, full-suite, lint and violation gates are
on the transition of the same name, `transition "set complete perspective"
current_perspective=<lens>`. Reproduced on 6fcd85e: thirteen calls from `recon`
in a fresh repo give 13/13, exit 0.

`sahjhan event set_member_complete`, given all its fields, writes the same row
and also exits 0 from `recon`.

The taught command leaves the state in `fix_loop`, so the next taught step
(`transition lens_rotate`) fails, and so does `all_perspectives` at 13/13.
`lens_rotate` needs `perspective_clean`, takes an argument the text omits, and
leads to `audit`; check that route before teaching it.

Ruled by the owner on 2026-12-23 (comment): fix it here and in sahjhan. Here:
teach the transition, and have the Bash guard refuse both ungated ways of
marking a lens complete. This does not wait for the ask to sahjhan beside it.

Done when a test takes the command the skill files teach, runs it with the real
binary on a run that has not met the lens gates, and finds it refused; the guard
refuses the `set` form and the raw event; and the taught sequence walks from a
clean lens to the next lens, and from the 13th to `all_perspectives`.

## log
- 2026-12-23T18:06Z created
- 2026-12-23T18:07Z handoff by claude (e77145ab-711c-48e1-8f47-f93993ef61ca)
- 2026-12-23T18:40Z handoff by claude (e77145ab-711c-48e1-8f47-f93993ef61ca)
- 2026-12-24T02:03Z open→doing — claimed by claude (f2ede077-1ebe-481a-b054-b895568764e4)
- 2026-12-24T02:07Z doing→done — verify exit 0 @ 8e02835+15

## comments
- 2026-12-23T18:40Z [claude (e77145ab-711c-48e1-8f47-f93993ef61ca)] Owner, 2026-12-23, in session. Asked whether to fix lens completion in holtz now (teach the gated command and block both ungated ways of marking a lens complete) or wait for sahjhan, verbatim: "yes, let's belt-and-suspenders it and fix here and in sahjhan. don't work through anything now though, just get all the tasks filed and wrap up". So both: this task goes ahead without waiting on the ask ho-esqb98f, and the ask stands.
- 2026-12-24T01:31Z [claude (f2ede077-1ebe-481a-b054-b895568764e4)] Owner, 2026-12-23, in session. Told that sahjhan 0.29.1 gates `set complete perspective X` itself, so refusing it in the guard would block a correct command, chose "Guard the raw event only (Recommended)" over "Refuse both, as ruled". The option read: move the pin first; the skill keeps teaching `set complete perspective`, which now runs the gates; the guard refuses the hand-written `event set_member_complete`, which the engine refuses too; a real-binary test proves the taught command is refused when the gates are not met. This replaces the guard half of the earlier 2026-12-23 ruling.
- 2026-12-24T02:07Z [claude (f2ede077-1ebe-481a-b054-b895568764e4)] Done on sahjhan 0.29.1. The route after a lens was already in the config and never taught: `lens_rotate <lens>` to `audit`, sweep there, `fix_loop_start` to `awaiting_clear`, /clear, `resume`. It does not repeat the merge. Step 14 teaches it, and a test runs Step 14's own commands in document order for all 13 lenses and on to `all_perspectives`.
  
  Two things the route turned up. `audit` is also the state of the first audit pass, and SKILL.md's phase table sent any run in it to phase-audit.md, which starts by dispatching Justine; both files now ask whether a lens is complete. And the diagram sent a rotated sweep to `iteration_boundary`, which has no edge out of `audit`.
  
  A consequence for the owner: each lens after the first now costs the user one /clear, twelve in a full run. The config always asked for it. tqdm run 2 did not pay it, because the ungated command left the run in the fix loop.
- 2026-12-24T03:13Z [claude (f2ede077-1ebe-481a-b054-b895568764e4)] Owner, 2026-12-23, in session. Asked whether one /clear per lens is acceptable (each lens after the first needs one, twelve in a full run; removing it means a finished lens returning straight to the fix loop), answered: "Yes."
