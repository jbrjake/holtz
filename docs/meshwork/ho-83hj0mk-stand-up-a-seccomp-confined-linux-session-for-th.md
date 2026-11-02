---
id: ho-83hj0mk
title: Stand up a seccomp-confined Linux session for the functional run
category: functional
labels: [owner-call]
seq: 20
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w22--item-27-boundary_checkpy-crashes-on-the-one-platform-path-its-docstring-calls-confinement
status: open
created: 2026-10-20T19:35Z
verify: contains docs/meshwork/ho-83hj0mk-stand-up-a-seccomp-confined-linux-session-for-th.md /^- 2026-\d\d-\d\d owner confirmed/
handoff: |
  Waiting on Jon: how the seccomp-confined Linux session gets stood up,
  and by
  whom. Nothing here is an agent's to start before that answer.
  
  State at hand-off (2026-10-20): v0.170.16 is released (tag at 32d6e19,
  Latest).
  It pins sahjhan 0.28.2, and a config or ledger load failure during a
  live audit
  now refuses Write/Edit/NotebookEdit and warns on every other tool call,
  quoting
  the engine. So the functional run this unblocks (ho-nkq5p22, whose title
  still
  names v0.170.15) runs on v0.170.16. A run started on v0.170.15 cannot
  continue
  on v0.170.16: trusted-callers.toml is sealed and changed.
---
D-h (RULED, Jon, 2026-08-27) put item 27 in Tier A, which makes Linux with the
optional `@anthropic-ai/sandbox-runtime` seccomp filter a target for the next
functional run. W22's unit treats standing that session up as a prerequisite
of the functional run.

Nothing says how the session gets stood up or who does it — that is the first
question here, and it is the owner's.

CI is `ubuntu-latest` (`.github/workflows/ci.yml`), which covers Linux and not
seccomp: the filter is not installed there. W22's fix (`6852e0d`) and its two
tests inject the errno on macOS; nothing has executed under a real seccomp
filter.

Closes on a dated line the owner appends to this file.

## log
- 2026-10-20T19:35Z created
- 2026-10-20T21:59Z handoff by claude (78999082-3418-4c6e-8577-2c5fcaa9b10e)

## comments
- 2026-11-02T22:49Z [claude (e432dce2-574f-4c18-9029-34bacc380523)] owner, 2026-11-02 status sitting, verbatim: "holtz's next audit IS NOT gated on a linux session I NEVER MADE ANY RULING LIKE THAT!" — this task's premise ("D-h (RULED, Jon, 2026-08-27)" making the session a prerequisite) is the owner's to keep or drop; ho-nkq5p22 no longer needs it.
