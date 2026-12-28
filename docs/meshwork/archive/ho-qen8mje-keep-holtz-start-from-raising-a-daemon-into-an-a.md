---
id: ho-qen8mje
title: Keep holtz-start from raising a daemon into an audit already marked terminated
category: fixes
parent: "ho-9sszgx6"
seq: 60
verify: contains tests/test_sandbox_control.py /def test_[a-z0-9_]*stale_terminated/
docs: [skills/holtz/references/phase-recon.md#run-initialization, docs/ARCHITECTURE.md#enforcement-hooks]
relates: ["ho-fjtbqef"]
status: done
created: 2026-12-08T04:19Z
---
`primer.py` and `sandbox_control.py` both run on `UserPromptSubmit`. When the
recorded `daemon-init-pid` is dead, `primer.py` writes `terminated` for it on
the same prompt that `sandbox_control.arm()` handles: `arm()` starts a new
daemon and `_record_init_pid` copies the new PID, but nothing in `arm()`
removes `terminated`. Only `disarm()`'s `_clear_audit_markers` does. The new
daemon comes up inside an audit every hook treats as dead: each tool call is
refused with AUDIT TERMINATED, and the Stop hook's `terminated` fast path stops
the new daemon at the next turn end. Typing `holtz-start` again repeats it. The
way out today is `holtz-stop`, then `holtz-start`.

Evidence, tqdm, all in the second 03:40:08 (22:40:08 local):
`terminated` written (`init_pid: 46626`, `detected_by: primer`),
`daemon.pid` and `daemon-init-pid` both 47480, daemon 47480 started, the
socket re-bound. The ledger was `idle` with 1 event and no run ledger, so
nothing was lost, yet the restarted session e7cd15c1 got AUDIT TERMINATED on
its first Bash call.

Open: what `arm()` should do with a stale marker. Possible answers include
clearing it when no run has started and refusing with a receipt that names
`holtz-stop`. The "session key lost" premise holds only once a run has
started. Ask before choosing if the code and docs do not settle it.

Done when `tests/test_sandbox_control.py` holds a test whose name carries
`stale_terminated` that arms with a dead init PID and a `terminated` marker
present, and asserts the ruled outcome.

## log
- 2026-12-08T04:19Z created
- 2026-12-24T16:03Z open→doing — claimed by claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)
- 2026-12-24T16:21Z doing→done — verify exit 0 @ 0718ade+23

## comments
- 2026-12-24T15:20Z [claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)] After ho-kwfxx7s the primer no longer writes terminated on an idle or finished audit, which was the tqdm case. What is left: holtz-start on an audit whose daemon died mid-run, and projects that already carry the marker. The question for the owner stands for those.
- 2026-12-24T16:03Z [claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)] Owner, 2026-12-24, in session. Asked: "Should holtz-start clear a dead audit and arm for the next one?", with the proposal that holtz-start say the old run is over, clear the marker and arm for the next audit. Answer, verbatim: "yes".
- 2026-12-24T16:05Z [claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)] Checked before building: the messages' reason is wrong. After a daemon was killed mid-run, a new one recorded a restricted event on the same ledger and ledger verify passes, so the key's loss does not make a ledger unwritable. What is lost is the quiz bank, which lives only in the daemon's memory and is writable only in recon. Without it no quiz_posed or quiz_answered is recorded and no further lens can complete, so the ruling's premise holds after recon. In recon, and after the last lens, a run could be carried on; the ruling ends it there too, and the owner is told.
- 2026-12-24T16:21Z [claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)] Built as ruled. arm() records the run as over (_common.end_run writes ended-run, naming the run), clears the marker and says so in its receipt. The primer keeps quiet on the two words, so it no longer rewrites the marker on the same prompt. Every message now gives the lost quiz answers as the reason and names both words. The agent cannot write ended-run: the guard denies redirect, cp, tee and Write.
