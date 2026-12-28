---
id: ho-vcsset2
title: Send interpreter writes to source through the TDD gate
category: fixes
parent: ho-zbavnmz
seq: 24
relates: [ho-6meqbzf]
verify: contains tests/test_bash_source_write_gate.py /def test_[a-z0-9_]*interpreter_heredoc/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f3-the-shell-write-tdd-gate-judges-the-wrong-actor-and-misses-most-writes
status: done
created: 2026-12-23T18:06Z
blocked-reason:
---
`_bash_write_targets` sees redirects, `tee` and `sed -i`. It returns `[]` for a
`python3 - <<EOF` heredoc that opens a source file for writing, for `perl -pi`
and for `patch`. Four source fixes in tqdm run 2 went in that way with no
`tdd_evidence`, and `fix_commit` does not ask for it.

A static reader cannot catch every interpreter write. The protected-path check
already reads interpreter bodies for managed files; see how far that carries.
The other half may be a `fix_commit` gate on this finding's `tdd_evidence`,
which needs no parsing.

Open, the owner's call: which half, or both.

Done when the named test drives a heredoc write to source with no failing test
and finds it stopped, at the write or at `fix_commit`.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T18:04Z open→blocked — a question for the director: Source written from inside an interpreter (a python heredoc, perl -pi, patch) skips the failing-test gate. Stop it at the write by reading the interpreter's code, at fix_commit by requiring that finding's failing-test evidence, or both?
- 2026-12-24T18:14Z blocked→open — director answered
- 2026-12-24T18:30Z open→doing — claimed by claude (7d870018-9648-49d5-b8c3-2dbd151b5426)
- 2026-12-24T18:40Z doing→done — verify exit 0 @ e362497+9

## comments
- 2026-12-24T18:14Z [claude (7d870018-9648-49d5-b8c3-2dbd151b5426)] director, asked "Source written from inside an interpreter (a python heredoc, perl -pi, patch) skips the failing-test gate. Stop it at the write by reading the interpreter's code, at fix_commit by requiring that finding's failing-test evidence, or both?": "sure, no strong opinions. (To: require that finding's failing-test evidence at fix_commit, which needs no parsing.)"
