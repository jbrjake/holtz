---
id: ho-rhq909x
title: Key hardening batches on files and give the second commit a way out
category: fixes
parent: ho-96d8n26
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

## comments
- 2026-12-25T04:28Z [claude (6db27e46-b936-4c52-9a0b-097cb7982f68)] The parsing half is done by ho-haspcw2: parse_location now returns the first place of a list, so `tqdm/_monitor.py:38-39 (atexit.register(self.exit)); tqdm/std.py:771` gives `tqdm/_monitor.py`. Left here: text that names no file (`Project root (missing .github/workflows/)`) still comes back whole, a test through module_of, and the refusal message.
