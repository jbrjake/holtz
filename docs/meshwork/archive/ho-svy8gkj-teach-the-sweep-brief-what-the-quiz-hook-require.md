---
id: ho-svy8gkj
title: Teach the sweep brief what the quiz hook requires
category: fixes
parent: ho-07tawnn
seq: 32
needs: [ho-qh1r52e]
verify: "all(contains skills/holtz/references/phase-fix-loop.md /LENS: /, contains tests/test_sweep_brief.py /def test_every_sweep_that_follows_the_brief_is_asked_and_passes/)"
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f4-the-lens-quiz-does-not-test-the-sweep
status: done
created: 2026-12-23T18:06Z
---
Nothing in the skill or agent files says that a sweep agent must end on a plain
message starting `LENS: <lens>`, that its answers go in the same form, that five
source files must be opened with Read, or that the artifact must exist. tqdm run
2 learned it from `lens_quiz.py` and lost sweeps doing so. Teach whatever the
quiz task leaves in place, with a contract test tying the text to the hook.

## log
- 2026-12-23T18:06Z created
- 2026-12-25T00:39Z open→doing — claimed by claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)
- 2026-12-25T00:43Z doing→done — verify exit 0 @ a73ffbf+7

## comments
- 2026-12-25T00:43Z [claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)] Three defects in `lens_quiz.py` had to go with the brief, because every sweep that says `LENS:` now reaches the quiz. In tqdm run 2 second sweeps never said it, so none of these showed.
  
  - A second sweep of a lens was blocked with "Could not parse answers" and never shown the questions: the hook posed only when the lens had no `quiz_posed` yet. Reproduced on a real daemon. It now poses whenever the message carries no answers.
  - Failed attempts were counted over the whole run, so a miss or two in each sweep exhausted the lens, which only the user can clear. They now count from the lens's last `quiz_answered`, an event only a trusted hook can write.
  - The lens keywords were looked for in the transcript's text only. In auto mode the report is the input of `SubagentHandback`, not text, so a report that named everything it checked was blocked. The report now counts.
  
  Live, 2026-12-24, auto mode, real daemon, five small functions: two general-purpose agents given the brief word for word each wrote the file, were asked once and scored 5/5.
  
  Not changed: a lens that was exhausted and later passes still blocks `converge` until the user accepts it (`quiz_exhaustions_resolved`).
