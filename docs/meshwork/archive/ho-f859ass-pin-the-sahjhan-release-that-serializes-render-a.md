---
id: ho-f859ass
title: "Pin the sahjhan release that serializes render and seal, and drive concurrent finding writers against it"
category: fixes
seq: 12
parent: "ho-z4x8jgy"
needs: ["ho-0mvwg8q"]
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f1-concurrent-finding-writes-record-permanent-violations
verify: "all(lacks enforcement/hooks/_resolve.py /SAHJHAN_VERSION = \"0\\.28\\.[0-2]\"/, exists tests/test_concurrent_ledger_writers.py, contains tests/test_concurrent_ledger_writers.py /def test_/)"
status: done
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
- 2026-10-28T17:18Z open→doing — claimed by claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)
- 2026-10-28T17:55Z doing→done — verify exit 0 @ d83f94c+4

## comments
- 2026-10-28T17:18Z [claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)] Verify corrected before start, not after: it read lacks /SAHJHAN_VERSION = "0\.28\./, which assumed the answering release would be 0.29 or later. sahjhan answered in v0.28.3, a patch, so the pin this task asks for would have failed it forever. Now lacks /SAHJHAN_VERSION = "0\.28\.[0-2]"/: red on 0.28.2, green on 0.28.3 or later. The two test-file clauses are unchanged.
- 2026-10-28T17:55Z [claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)] Done in d83f94c: pin 0.28.3 (SHA256SUMS-verified, bin/sahjhan --version 0.28.3) and tests/test_concurrent_ledger_writers.py, two tests. Parallel findings in waves of 10 beside 4×5 PostToolUse chains; and the seal-overwrite shape alone, 20 rounds of 10 serial findings beside 6 recorders, verified only when quiet. RED 13/13 on 0.28.2: 22–39 violations and 3–9 in triples in the three runs whose lists were read, the second shape reproduced for the first time. GREEN 5/5 on 0.28.3. Sizing: one burst is over in ~30 ms, before a hook reaches sahjhan, so the writers keep sending waves while the chains run. bash_guard._recorded_violations stays check-then-act, named in the commit and left to ruling ho-v4915gd.
