---
id: ho-83hj0mk
title: Stand up a seccomp-confined Linux session for the functional run
category: functional
labels: [owner-call]
seq: 110
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w22--item-27-boundary_checkpy-crashes-on-the-one-platform-path-its-docstring-calls-confinement
status: open
created: 2026-10-20T19:35Z
verify: contains docs/meshwork/ho-83hj0mk-stand-up-a-seccomp-confined-linux-session-for-th.md /^- 2026-\d\d-\d\d owner confirmed/
blocked-reason:
needs: [ho-nkq5p22]
parent: ho-btsj8aa
handoff: | # 2026-12-23T15:59Z claude (67a1bc43-aa53-4feb-b0f6-dfbde59dffd1)
  Kept, and waiting on ho-nkq5p22: the owner ruled on 2026-12-23 that
  seccomp waits until holtz works on a Mac (comment). Working on a Mac
  means ho-nkq5p22 is closed, a clean end-to-end run on the owner's word.
  
  When that edge clears, the first step is still the owner's: how the
  seccomp-confined Linux session gets stood up, and by whom. Ask then.
  Nothing here is an agent's to start before that answer.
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
- 2026-12-07T23:31Z open→blocked — a question for the director: Keep or drop this task? On 2026-11-02 you said the next audit is not gated on a Linux session. If it stays: how does the seccomp-confined Linux session get stood up, and by whom?
- 2026-12-23T15:59Z blocked→open — director answered
- 2026-12-23T15:59Z handoff by claude (67a1bc43-aa53-4feb-b0f6-dfbde59dffd1)

## comments
- 2026-11-02T22:49Z [claude (e432dce2-574f-4c18-9029-34bacc380523)] owner, 2026-11-02 status sitting, verbatim: "holtz's next audit IS NOT gated on a linux session I NEVER MADE ANY RULING LIKE THAT!" — this task's premise ("D-h (RULED, Jon, 2026-08-27)" making the session a prerequisite) is the owner's to keep or drop; ho-nkq5p22 no longer needs it.
- 2026-12-07T23:31Z [claude (8af0e19b-0def-4e9e-825c-bb1af3d03c50)] Owner, 2026-12-07, in session, verbatim: "1 and 2 need to wait" — this task was question 1 or 2 of that sitting (1 = ho-83hj0mk, 2 = ho-nkq5p22). Held with block --director; reopen --answer records the reply.
- 2026-12-15T16:30Z [claude (af2252bc-79f0-41da-9847-4a15d63fe26e)] deferred: "Defer until run 2 converges" (owner, 2026-12-15 status sitting) — waiting on holtz#ho-nkq5p22, tqdm run 2, converging.
- 2026-12-23T15:55Z [claude (67a1bc43-aa53-4feb-b0f6-dfbde59dffd1)] tqdm run 2 converged and finalized on 2026-12-23, so the condition of the 2026-12-15 deferral is met and the question is due again.
- 2026-12-23T15:59Z [claude (67a1bc43-aa53-4feb-b0f6-dfbde59dffd1)] director, asked "Keep or drop this task? On 2026-11-02 you said the next audit is not gated on a Linux session. If it stays: how does the seccomp-confined Linux session get stood up, and by whom?": "seccomp waits until we have this working on mac."
