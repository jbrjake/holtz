---
id: ho-qh1r52e
title: Make the lens quiz test the sweep instead of prior knowledge
category: fixes
parent: ho-07tawnn
seq: 30
verify: "all(contains docs/ARCHITECTURE.md /^#+ .*[Ww]hat the lens quiz proves/, contains agents/quiz-blind-reader.md /^tools: \\[\\]$/, contains hooks/hooks.json quiz_blind_check.py, contains tests/test_quiz_blind_check.py /def test_stage_check_refill_check_finalize/)"
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f4-the-lens-quiz-does-not-test-the-sweep
status: done
created: 2026-12-23T18:06Z
blocked-reason:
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
- 2026-12-25T00:06Z open→doing — claimed by claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)
- 2026-12-25T00:27Z doing→done — verify exit 0 @ 7b40abc+21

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
- 2026-12-25T00:28Z [claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)] Built the blind check. Facts later work may need, all measured 2026-12-24 on Claude Code 2.1.358:
  
  - `tools: []` or a blank `tools:` gives a subagent no tools. Leaving the key out gives it all of them. No `model:` key means the session's model.
  - The host ends an agent at its 9th stop in a row that a hook blocks.
  - A block reason of 30 KB arrives whole. One of 60 KB is cut, and the full text is written to the session's `tool-results/hook-*.txt`, which the orchestrator can read and `spill_guard.py` does not cover (it handles Bash spills only). So the questions go out 20,000 characters at a time.
  - Live run on a real daemon, headless, 65 made-up questions: 2 batches, 18 s, all 26 known-fact questions dropped, 7 of 39 random ones dropped by luck, no question text in the main session, no tool use, nothing spilled.
  - Recomputed from the raw answers of the earlier runs: after one check another run gets 10 of 98 and 8 of 60 survivors right.
  
  Two choices the approved shape did not cover, reported to the owner in session: on the third check a lens that would be left with no question keeps its last ones, because it could never complete otherwise; and the lens quiz now poses only checked questions, so one staged after finalize is never asked.
  
  Not measured: a whole audit. The next real run's `quiz_blind_check` rows (`asked`, `guessed`) give the drop rate.
- 2026-12-25T00:35Z [claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)] Auto mode, measured the same day on 2.1.358 (`claude -p --permission-mode auto`): the host gives every subagent a `SubagentHandback` tool to report with, even one whose frontmatter says `tools: []`, so the reader's tool-use check ignores that one name. A SubagentStop hook still fires on the hand-back, `last_assistant_message` is the report, and a block comes back to the agent as "Your report wasn't delivered because a SubagentStop hook blocked it". The caller gets only the report that was let through. So the walk-away in the postmortem's F4, seen on an older version, is closed by the host. Live blind check in foreground, background and background auto mode: all three asked 65, dropped all 26 known facts, and left no question text in the orchestrator's transcript.
