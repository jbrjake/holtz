---
id: ho-qh1r52e
title: Make the lens quiz test the sweep instead of prior knowledge
category: fixes
parent: ho-07tawnn
seq: 30
verify: contains docs/ARCHITECTURE.md /^#+ .*[Ww]hat the lens quiz proves/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f4-the-lens-quiz-does-not-test-the-sweep
status: open
created: 2026-12-23T18:06Z
blocked-reason:
handoff: | # 2026-12-25T00:04Z claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
  Approved, not started. No code written. Jon, 2026-12-24, asked whether
  to add a blind
  check to recon: "sure".
  
  **It should work.** On the questions already measured, dropping what one
  blind run got
  right leaves questions the other blind runs get 18 of 158 on (11%),
  against 35% and 67%
  before. One check keeps about 16 of 25, so the writer needs a refill
  pass or two.
  
  **Proposed shape, nothing probed yet:**
  - `agents/quiz-blind-reader.md`, an agent with no tools. Check first, in
  the installed
  binary and by running it, how frontmatter says "no tools": `tools:` left
  out means all
  of them.
  - Its SubagentStop hook does what `lens_quiz.py` does for a sweep. First
  stop: block, with
  the unchecked questions and options as the reason. Second stop: grade,
  take the ones it
  got right out of the vault, mark the rest `checked`, and tell it to
  reply with how many
  each lens is short. The `quiz-bank` key is writable in recon only, which
  is when this
  runs. Refuse the run if the transcript shows any tool use
  (`lens_evidence.py` reads
  transcripts already).
  - `quiz_capture.py` refuses `--finalize` while a question is unchecked
  or a lens is short,
  and names them. `recon_complete` already waits on `quiz_bank_generated`,
  so no new gate.
  - It has to end: after the third check, accept a short lens and say so.
  `PASS_THRESHOLD`
  in `lens_quiz.py` handles 1 to 5 questions.
  - Record each check as an event with counts only, so the next run shows
  the drop rate. No
  question text may reach the ledger
  (`test_quiz_stage_stays_off_the_ledger.py`).
  - `phase-recon.md` steps: stage, blind check, refill, check again,
  finalize. Then update
  "What the lens quiz proves" in docs/ARCHITECTURE.md, whose first bullet
  this answers.
  
  A new daemon-calling hook has to be added to `TRUSTED_SCRIPTS` in
  `scripts/hash-trusted-callers.sh` by hand, or the daemon refuses it
  silently.
  
  The task's verify already passes, because the ARCHITECTURE section
  shipped. Tighten it to
  a test of the blind check before closing.
---
An agent with no tools answered 64 of 64 of tqdm run 2's quiz questions. Three of
the 13 sweeps looked the answers up after being asked. A blocked agent can leave
through the harness's hand-back tool, and the five-Read rule can be met after the
sweep is over, while reading with `sed` counts as nothing. GitHub #73's aim was
that a lens cannot be closed without its sweep being done.

Open, the owner's call; this is a design question before it is a fix. Options to
put to him: ask about what the run changed (code no model has seen); grade the
sweep's artifact against the files the lens names; count any tool that reads a
source file, before the first `LENS:` message only; or drop the quiz and gate on
what the sweep's transcript shows.

Not measured: an obscure target. Repeat the no-tools control on one before
choosing.

Done when the choice is made, built, and `docs/ARCHITECTURE.md` has a section
saying what the quiz proves and what it does not.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T22:55Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T23:00Z doing→blocked — a question for the director: Add a blind check to recon? An agent with no tools answers the staged quiz questions, a hook drops the ones it gets right, and the writer replaces them. Without it about 3 lens quizzes in 10 can still be guessed; with it, only by luck. Cost: one small no-tools agent per run and a second pass by the writer.
- 2026-12-25T00:04Z blocked→open — director answered
- 2026-12-25T00:04Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-25T00:04Z doing→open
- 2026-12-25T00:04Z handoff by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)

## comments
- 2026-12-24T22:19Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] Owner, 2026-12-24, in session. Asked what the lens quiz should prove, with the suggestion of asking about code the run itself changed, after repeating the no-tools control on a less famous project. His words: 'more detailed questions that are harder to guess?' A direction, put as a question: measure whether more detailed questions defeat an agent with no tools before building.
- 2026-12-24T23:00Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] Measured 2026-12-24, one model (opus), blind = no tools, honest = read the files and then answered with no tools.
  - Run 2's quiz: blind 64/64. The same instructions on this repo, which no model has memorised: blind 11/20 twice.
  - One-off sets written to be as hard as possible: blind 4 and 2 of 20 (this repo), 6 and 6 of 20 (tqdm); honest 40/40.
  - Sets written by an agent following the new phase-recon.md: blind 9, 6, 11 of 25; honest 25/25.
  - The same with one more rule (avoid what good engineering would predict), three lenses: blind 9, 10, 11, 10 of 15 against 24/45 for those lenses without it; honest 14/14. No better, so not shipped.
  So harder questions do separate the two, but a writer cannot tell which of its questions are guessable, because it knows the answers. 8 of 27 lens-runs of the new kind would still have passed blind (4 of 5 right).
  Built: evidence instead of answer text, the new instructions, docs/ARCHITECTURE.md "What the lens quiz proves". Left: a blind check. An agent type with no tools answers the staged questions during recon, a hook that can read the vault drops the ones it gets right, and the writer refills those lenses.
- 2026-12-25T00:04Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] director, asked "Add a blind check to recon? An agent with no tools answers the staged quiz questions, a hook drops the ones it gets right, and the writer replaces them. Without it about 3 lens quizzes in 10 can still be guessed; with it, only by luck. Cost: one small no-tools agent per run and a second pass by the writer.": "sure"
