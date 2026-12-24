---
id: ho-gax737z
title: Recognise the sahjhan path the primer prints
category: fixes
parent: ho-zbavnmz
seq: 26
verify: contains tests/test_tdd_courier.py /def test_[a-z0-9_]*platform_binary_name/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f22-the-primer-prints-a-command-the-tdd-courier-ignores
status: done
created: 2026-12-23T18:06Z
---
The primer prints `…/bin/sahjhan-aarch64-apple-darwin`.
`_extract_sahjhan_subcmd` returns `None` for that name, so a
`test_failed_before_fix` typed with it is recorded and yields no `tdd_evidence`,
and the fixer's next edit is refused. Check what else keys on the same function.

Done when the event typed with each vendored binary name yields evidence.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T19:53Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T20:01Z doing→done — verify exit 0 @ 27fa724+12

## comments
- 2026-12-24T20:01Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] The same reading let an agent past the guard: 'sahjhan-<platform> reseal' and '… event quiz_exhausted_resolved' were allowed, and the audit's own config was not enforced on a call typed that way. Fixed with it: names_sahjhan in _shell_norm.py is the one answer. No sign in the tqdm transcripts that either refused command was run that way.
