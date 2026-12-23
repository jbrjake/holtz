---
id: ho-rhq909x
title: Key hardening batches on files and give the second commit a way out
category: fixes
parent: ho-ws1mcvk
seq: 49
relates: [ho-haspcw2]
verify: contains tests/test_hardening_batch.py /def test_[a-z0-9_]*prose_location/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f19-hardening-batches-key-on-prose
status: open
created: 2026-12-23T18:06Z
---
`hardening_batch.py` takes the directory of whatever `parse_location` returns, so
a location with a comment or a second file gives a module name such as
`tqdm/_monitor.py:38-39 (atexit.register(self.exit)); tqdm`.

An agent making its second hardening commit is refused and told to run
`fix_commit`, which refuses `fault_injected` findings. The message should name
`hardening_batch.py --record --module <dir>`.

Done when such a location lands in `tqdm`, and the commit gate's refusal names a
command that works for the findings in hand.

## log
- 2026-12-23T18:06Z created
