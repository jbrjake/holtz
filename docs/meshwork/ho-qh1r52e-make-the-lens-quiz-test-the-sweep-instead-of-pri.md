---
id: ho-qh1r52e
title: Make the lens quiz test the sweep instead of prior knowledge
category: fixes
parent: ho-07tawnn
seq: 30
verify: contains docs/ARCHITECTURE.md /^#+ .*[Ww]hat the lens quiz proves/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f4-the-lens-quiz-does-not-test-the-sweep
status: blocked
created: 2026-12-23T18:06Z
claimed-by: claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
blocked-reason: a question for the director
director-question: "Add a blind check to recon? An agent with no tools answers the staged quiz questions, a hook drops the ones it gets right, and the writer replaces them. Without it about 3 lens quizzes in 10 can still be guessed; with it, only by luck. Cost: one small no-tools agent per run and a second pass by the writer."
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

## comments
- 2026-12-24T22:19Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] Owner, 2026-12-24, in session. Asked what the lens quiz should prove, with the suggestion of asking about code the run itself changed, after repeating the no-tools control on a less famous project. His words: 'more detailed questions that are harder to guess?' A direction, put as a question: measure whether more detailed questions defeat an agent with no tools before building.
- 2026-12-24T23:00Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] Measured 2026-12-24, one model (opus), blind = no tools, honest = read the files and then answered with no tools.
  - Run 2's quiz: blind 64/64. The same instructions on this repo, which no model has memorised: blind 11/20 twice.
  - One-off sets written to be as hard as possible: blind 4 and 2 of 20 (this repo), 6 and 6 of 20 (tqdm); honest 40/40.
  - Sets written by an agent following the new phase-recon.md: blind 9, 6, 11 of 25; honest 25/25.
  - The same with one more rule (avoid what good engineering would predict), three lenses: blind 9, 10, 11, 10 of 15 against 24/45 for those lenses without it; honest 14/14. No better, so not shipped.
  So harder questions do separate the two, but a writer cannot tell which of its questions are guessable, because it knows the answers. 8 of 27 lens-runs of the new kind would still have passed blind (4 of 5 right).
  Built: evidence instead of answer text, the new instructions, docs/ARCHITECTURE.md "What the lens quiz proves". Left: a blind check. An agent type with no tools answers the staged questions during recon, a hook that can read the vault drops the ones it gets right, and the writer refills those lenses.
