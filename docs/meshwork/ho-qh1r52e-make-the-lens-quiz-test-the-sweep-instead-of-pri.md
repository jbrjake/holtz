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

## comments
- 2026-12-24T22:19Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] Owner, 2026-12-24, in session. Asked what the lens quiz should prove, with the suggestion of asking about code the run itself changed, after repeating the no-tools control on a less famous project. His words: 'more detailed questions that are harder to guess?' A direction, put as a question: measure whether more detailed questions defeat an agent with no tools before building.
