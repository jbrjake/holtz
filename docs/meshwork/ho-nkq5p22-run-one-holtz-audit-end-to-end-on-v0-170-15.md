---
id: ho-nkq5p22
title: Run one Holtz audit end to end on v0.170.15
category: functional
labels: [owner-call]
seq: 30
needs: [ho-f859ass, ho-8d7yrc6, ho-e4ek1jq]
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#p1--before-functional-testing
status: open
created: 2026-10-20T19:35Z
verify: contains docs/meshwork/ho-nkq5p22-run-one-holtz-audit-end-to-end-on-v0-170-15.md /^- 2026-\d\d-\d\d owner confirmed/
relates: [ho-83hj0mk, ho-whmfx2g]
blocked-reason:
handoff: | # 2026-12-08T03:26Z claude (7c031498-e8e3-4931-b087-47fedddf2953)
  Not started. Run 2 of the tqdm audit runs on v0.170.51, released
  2026-12-08 (tag at merge d0d3319, Latest; the notes are the GitHub
  release's body). The owner ruled
  2026-11-02 that it does not wait on a Linux session, and said 2026-12-07
  "next session we'll cut a release so we can get this tested in tqdm".
  Install or update the plugin to v0.170.51 and restart Claude Code before
  starting; a run started on v0.170.16 cannot continue on it (sealed
  trusted-callers.toml).
  
  Against run 1's postmortem
  (docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md), by commit:
  
  - F1 render/seal race: sahjhan 0.28.3's lock, pinned in d83f94c;
  v0.170.51
  pins sahjhan 0.29.0 (709a242). The residual (a hook killed between its
  ledger append and its manifest save records a permanent
  protocol_violation
  and ends the run) stays, as ruled. Step 6-8 subagents record their own
  findings: 3860286.
  - F2 quiz answers: out of bash_command events, f3564c6. Subagent
  transcripts
  read-denied from holtz-start, d7764d2. A subagent's spilled Bash output
  read-denied when it stops, 2474baf. Still readable: non-Bash spills, a
  subagent's background-shell output under /private/tmp/claude-<uid>/.../
  tasks/, and a running background subagent's spills.
  - F3/F4 guard misreads: a72776f, b34f6ba, 62f2169, 716ab99, 9fbeb24,
  f042e12; ruby 3.3's --backtrace-limit, --crash-report and --parser,
  2238e13.
  - F5 Justine's summary: c833bf1. F6 $CLAUDE_PLUGIN_ROOT: 26f09b1.
  - F7 Stop-hook busy-wait: a turn ends while background agents run,
  2e51163;
  the Stop block and the daemon-stop denial name holtz-stop, 2e51163 and
  c0d5207. Background shells still block a turn end.
  - F8 double records: a667efc.
  - F9 STATUS header: the run reached through the active-ledger marker is
  named in all five run-scoped renders by sahjhan 0.29.0 (709a242);
  STATUS.md and SUMMARY.md name the audited project, 4cec72e.
  
  New and observable in run 2: holtz-start's receipt says the subagent
  transcripts are read-denied; a turn ending while agents run prints
  "Holtz
  audit in state '<state>': this turn ends while N background agents run";
  settings.local.json gains Read(...) deny rules that holtz-stop removes;
  STATUS.md reads `**Project:** tqdm` and `**Run:** 2`; a `perspective`
  outside the 13 lenses is refused at the event call with exit 4
  (b188ded).
  Everything about the deny rules was observed on macOS 2.1.327 only.
  
  Suite evidence for v0.170.51: pre-release check ALL PASSED at 68afbbe
  (3609 passed, 8 skipped, 91.04%); CI green on ubuntu-26.04 at 1afe90c,
  push
  and PR.
  
  Still owed to this run by its own units, unchanged: W11's real
  enforcement_merge, W07's fix_commit escape, and GitHub #73's quiz path.
  Closes on a dated line the owner appends.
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
- 2026-11-17T23:21Z handoff by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-18T18:46Z handoff by claude (782879fb-9218-4316-8a1f-8ab93bc429b9)
- 2026-12-07T23:31Z open→blocked — a question for the director: What does tqdm audit run 2 wait on: the next release (one carrying dev at or after 2474baf), or something else? It closes on a dated line you append to its file.
- 2026-12-08T00:11Z handoff by claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)
- 2026-12-08T01:10Z blocked→open — director answered
- 2026-12-08T03:25Z handoff by claude (7c031498-e8e3-4931-b087-47fedddf2953)
- 2026-12-08T03:26Z handoff by claude (7c031498-e8e3-4931-b087-47fedddf2953)

## comments
- 2026-10-20T21:59Z [claude (78999082-3418-4c6e-8577-2c5fcaa9b10e)] v0.170.16 is released (2026-10-20) and is now the release this run should exercise; the title still says v0.170.15. New in it and observable in such a run: a config or ledger load failure during a live audit refuses Write/Edit/NotebookEdit and warns on every other tool call, quoting sahjhan 0.28.2's message.
- 2026-10-22T18:08Z [claude (d6a43484-34e3-4240-af95-e90af6bbf809)] A first attempt ran on v0.170.16 on 2026-10-20: tqdm @ `35a6ee9`, macOS, not the seccomp session. It died in Steps 6–8 with 23 permanent `protocol_violation` events, all of them render races (ho-z4x8jgy, postmortem `docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md`). Against this task's owed list: #73's quiz path generated a bank and gated recon (`quiz_bank_generated` before `recon_complete`), found the bank leaking into the ledger (ho-8d7yrc6), and posed no quiz. W11's `enforcement_merge` and W07's `fix_commit` were never reached. The next attempt needs ho-f859ass and ho-8d7yrc6, now `needs` edges here, or a run with parallel subagents dies the same way.
- 2026-11-02T22:49Z [claude (e432dce2-574f-4c18-9029-34bacc380523)] owner, 2026-11-02 status sitting, verbatim: "holtz's next audit IS NOT gated on a linux session I NEVER MADE ANY RULING LIKE THAT!" — the needs edge on ho-83hj0mk is removed on that word.
- 2026-12-07T23:31Z [claude (8af0e19b-0def-4e9e-825c-bb1af3d03c50)] Owner, 2026-12-07, in session, verbatim: "1 and 2 need to wait" — this task was question 1 or 2 of that sitting (1 = ho-83hj0mk, 2 = ho-nkq5p22). Held with block --director; reopen --answer records the reply.
- 2026-12-08T01:10Z [claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)] director, asked "What does tqdm audit run 2 wait on: the next release (one carrying dev at or after 2474baf), or something else? It closes on a dated line you append to its file.": "ok i'm good now with the readme and release notes. commit the readme. leave the release notes as is. next session we'll cut a release so we can get this tested in tqdm."
- 2026-12-08T19:26Z [claude (cbb6949f-9687-4ad5-94f3-0588019d7e28)] Owner, 2026-12-08, in session, verbatim, choosing option A for tqdm run 2 (continue on 0.170.51 with a local workaround in tqdm: .gitignore `/docs/` → `/docs/*` + `!/docs/holtz/` marked assume-unchanged, HOLTZ_LINT in tqdm's .claude/settings.json env, restart): "ok. going with A. gitignore updated, settings added, claude restarted, ran holtz. we shall see. we do need to fix the bugs though..." Run 2 therefore exercises the fix loop with that workaround in place, not 0.170.51 as shipped.
