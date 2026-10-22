---
id: ho-f859ass
title: "Pin the sahjhan release that serializes render and seal, and drive concurrent finding writers against it"
category: fixes
seq: 12
parent: "ho-z4x8jgy"
needs: ["ho-0mvwg8q"]
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f1-concurrent-finding-writes-record-permanent-violations
verify: "all(lacks enforcement/hooks/_resolve.py /SAHJHAN_VERSION = \"0\\.28\\./, exists tests/test_concurrent_ledger_writers.py, contains tests/test_concurrent_ledger_writers.py /def test_/)"
status: open
created: 2026-10-22T18:05Z
---
Waits on the sahjhan ask. Then move the pin with
`scripts/update_sahjhan_pin.py`, and confirm `bin/sahjhan --version` itself:
`check_sahjhan_pin.py` exiting 0 only says the places agree.

Add `tests/test_concurrent_ledger_writers.py`. It needs a real binary, the real
holtz config, and N concurrent `event finding` writers as parallel
subprocesses, the shape one agent's parallel tool calls produce. Beside them,
in a loop, drive the PostToolUse chain by subprocess for unrelated read
commands: `post_tool_hook.py`, whose `bash_command` event is itself a manifest
load-modify-save (the seal-overwrite shape in §F1), and then `bash_guard.py`.
Cover both shapes. Assert zero `protocol_violation` events and a clean
`manifest verify` at the end.

Run it RED on 0.28.2 first and read why it fails. The race is a few
milliseconds wide, so size N and the loop until the unmodified pin fails on
every run, and say in the commit what that took. A test that is green on
0.28.2 cannot see this defect.

`bash_guard._recorded_violations` (`:105`) is check-then-act: tqdm run-1 seq
1935–1937 and 1939–1940 record the same violation twice. Once the engine
serializes verify, only a real mismatch reaches that path, but two hooks can
still both query before either writes. If it stays as it is, the commit names
it. Any edit to `bash_guard.py` means rerunning
`bash scripts/hash-trusted-callers.sh`.

## log
- 2026-10-22T18:05Z created
