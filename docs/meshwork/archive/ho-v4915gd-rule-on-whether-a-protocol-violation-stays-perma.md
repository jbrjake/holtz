---
id: ho-v4915gd
title: Rule on whether a protocol_violation stays permanent once the engine serializes render and seal
category: rulings
labels: [owner-call]
seq: 105
parent: "ho-z4x8jgy"
relates: ["ho-0mvwg8q"]
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f1-concurrent-finding-writes-record-permanent-violations
status: done
created: 2026-10-22T18:05Z
verify: contains docs/meshwork/ho-v4915gd-rule-on-whether-a-protocol-violation-stays-perma.md /^- 2026-\d\d-\d\d owner ruled/
---
A candidate item, unruled. `events.toml:259` makes `protocol_violation`
"permanent — no resolution pathway", and `no_violations`
(`transitions.toml:542`, `:609`) names a fresh run as the only way past it. On
tqdm run-1 all 23 violations were render races, so an hour of audit, 201
findings included, became unconvergeable with no tampering involved.

Once the sahjhan ask lands, a mismatch means a real out-of-band write, and
permanence is the design working. The question is whether that is enough.
Should `bash_guard` confirm a mismatch before it records one, for example by
re-verifying under the engine's lock? Does a violation whose cause is the
engine's own fault need a resolution channel, and if so, whose channel is it?

Closes on a dated line the owner appends to this file.

- 2026-11-17 owner ruled: "Keep it permanent" (session `6c8e018e`, AskUserQuestion). The option
  as put: status quo — a hook the harness kills mid-write, leaving the run ledger longer than its
  last seal, is recorded as a permanent violation and ends the run. Declined: not logging a ledger
  that only grew since its seal, and logging it but letting it clear. Asked after the owner's first
  answer, "seems like something temporary shouldn't be logged as permanent? i dunno."

## log
- 2026-10-22T18:05Z created
- 2026-11-17T22:58Z open→done — verify exit 0 @ 2109646+1

## comments
- 2026-10-28T17:17Z [claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)] New input for this ruling, from sahjhan's answer comment on sj-1zq2xr5 (v0.28.3). The engine half of F1 is closed: parallel findings and courier pings no longer open a window, and one manifest verify sample is consistent. One exposure remains, by the owner's ruling on sahjhan#sj-tz2yren. A writer killed between its ledger append and its manifest save leaves that ledger's hash stale, and manifest verify then reports the ledger modified (exit 2) until the next append to it reseals it. Claude Code kills a hook that overruns its timeout, and holtz's couriers are hooks, so every run ledger carries that exposure. sahjhan simulated it on 0.28.3: verify reported output/runs/1/ledger.jsonl modified, and the next event --ledger run1 resealed it clean. The question it adds: is a mismatch on a run ledger alone, followed by a clean verify after the next append, the same finding as tampering? The release notes leave this out; the comment is the only place it is written.
