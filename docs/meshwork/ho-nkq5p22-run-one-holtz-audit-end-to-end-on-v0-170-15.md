---
id: ho-nkq5p22
title: Run one Holtz audit end to end on v0.170.15
category: functional
labels: [owner-call]
seq: 30
needs: [ho-f859ass, ho-8d7yrc6]
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#p1--before-functional-testing
status: open
created: 2026-10-20T19:35Z
verify: contains docs/meshwork/ho-nkq5p22-run-one-holtz-audit-end-to-end-on-v0-170-15.md /^- 2026-\d\d-\d\d owner confirmed/
---
No audit has run end to end on this release; the release notes say so under
"known gaps". P1's band is "before functional testing", and that run is still
owed.

Owed to this run by their own units:

- **W22 / item 27** — on the seccomp-confined Linux session (the `needs`
  edge). D-h: every other P1 unit runs on that configuration too, in particular
  W02's worktree fixture (F1) and W22's own probe path. A macOS-only run leaves
  item 27's reason for being untested.
- **W11 / item 42** — drive one real per-actor `enforcement_merge`. The
  interleave tests run against `MockEnforcementDaemon`, a case-by-case port of
  `sahjhan/src/daemon/enforcement.rs` pinned by `TestTheMockMergesLikeTheEngine`.
  No test can do better: the daemon authenticates callers by content hash, so a
  test process is refused (`auth_failed`), and the only authenticated route is
  a hook subprocess whose read and write are atomic end to end.
- **GitHub #73's quiz path** waits on this run.

Also carried, with no route named:

- **W07 / item 3** — `fix_commit` as an escape is asserted structurally, never
  driven. A real daemon refuses `enforcement_write` from a test process, so no
  test can write the `suite_green` its gate reads. Its other two routes
  (`theoretical`'s courier, `fault_injected`'s hardening batch) are driven end
  to end against the real daemon.

Do not read the green suite as having covered any of these.

Closes on a dated line the owner appends to this file.

## log
- 2026-10-20T19:35Z created

## comments
- 2026-10-20T21:59Z [claude (78999082-3418-4c6e-8577-2c5fcaa9b10e)] v0.170.16 is released (2026-10-20) and is now the release this run should exercise; the title still says v0.170.15. New in it and observable in such a run: a config or ledger load failure during a live audit refuses Write/Edit/NotebookEdit and warns on every other tool call, quoting sahjhan 0.28.2's message.
- 2026-10-22T18:08Z [claude (d6a43484-34e3-4240-af95-e90af6bbf809)] A first attempt ran on v0.170.16 on 2026-10-20: tqdm @ `35a6ee9`, macOS, not the seccomp session. It died in Steps 6–8 with 23 permanent `protocol_violation` events, all of them render races (ho-z4x8jgy, postmortem `docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md`). Against this task's owed list: #73's quiz path generated a bank and gated recon (`quiz_bank_generated` before `recon_complete`), found the bank leaking into the ledger (ho-8d7yrc6), and posed no quiz. W11's `enforcement_merge` and W07's `fix_commit` were never reached. The next attempt needs ho-f859ass and ho-8d7yrc6, now `needs` edges here, or a run with parallel subagents dies the same way.
- 2026-11-02T22:49Z [claude (e432dce2-574f-4c18-9029-34bacc380523)] owner, 2026-11-02 status sitting, verbatim: "holtz's next audit IS NOT gated on a linux session I NEVER MADE ANY RULING LIKE THAT!" — the needs edge on ho-83hj0mk is removed on that word.
