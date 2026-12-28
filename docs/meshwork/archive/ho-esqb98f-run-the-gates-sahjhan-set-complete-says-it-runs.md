---
id: ho-esqb98f
title: Run the gates sahjhan set complete says it runs
category: asks
parent: ho-07tawnn
to: sahjhan
relates: [ho-6psdjah]
seq: 1
verify: contains tests/test_lens_scoped_completion.py /def test_[a-z0-9_]*set_complete_refuses/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f1-completing-a-lens-runs-none-of-its-gates
status: done
created: 2026-12-23T18:06Z
---
From holtz (sahjhan 0.29.0). `src/main.rs:317` documents `set complete` as
"Record member completion (runs gates)". `cmd_set_complete`
(`src/cli/status.rs:295`) checks that the set and member exist, then calls
`record_event`. No gate is evaluated.

holtz declares a transition named `set complete perspective` whose gates are
what a lens must meet. An agent that types `sahjhan set complete perspective X`
gets the completion without them. In the tqdm audit that finished 2026-12-23 all
13 completions came that way, five of them when the transition would have
refused (`min_elapsed` 120 s).

**What would resolve it.** Either `set complete` evaluates the gates the config
attaches to that completion, or the help text stops claiming it and a config can
say that a set's members are completed only through a transition. Which one is
sahjhan's to choose. The test: holtz's config, state `recon`, no other events;
`sahjhan set complete perspective component` exits non-zero and records nothing.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T01:59Z open→done — verify exit 0 @ 6aebbf5+7
