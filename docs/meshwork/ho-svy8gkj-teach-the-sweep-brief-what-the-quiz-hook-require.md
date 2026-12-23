---
id: ho-svy8gkj
title: Teach the sweep brief what the quiz hook requires
category: fixes
parent: ho-ws1mcvk
seq: 32
needs: [ho-qh1r52e]
verify: "contains skills/holtz/references/phase-fix-loop.md /LENS: /"
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f4-the-lens-quiz-does-not-test-the-sweep
status: open
created: 2026-12-23T18:06Z
---
Nothing in the skill or agent files says that a sweep agent must end on a plain
message starting `LENS: <lens>`, that its answers go in the same form, that five
source files must be opened with Read, or that the artifact must exist. tqdm run
2 learned it from `lens_quiz.py` and lost sweeps doing so. Teach whatever the
quiz task leaves in place, with a contract test tying the text to the hook.

## log
- 2026-12-23T18:06Z created
