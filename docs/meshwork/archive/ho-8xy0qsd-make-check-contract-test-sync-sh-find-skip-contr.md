---
id: ho-8xy0qsd
title: Make check_contract_test_sync.sh find [skip-contract] in a log larger than the pipe buffer
status: done
category: fixes
relates: [ho-e4ek1jq]
verify: "all(lacks scripts/check_contract_test_sync.sh /echo \"\\$1\" \\| grep/, exists tests/test_check_contract_test_sync.py)"
docs:
  - CLAUDE.md#running-tests
seq: 1
created: 2026-12-08T02:52Z
---

Release PR #89's CI (run 47971990284, dev at ab9b3d4) failed 'Contract test
sync check' although ab9b3d4's message carries [skip-contract]. The log
shows the cause: `scripts/check_contract_test_sync.sh: line 36: echo: write
error: Broken pipe`.

`_scan_for_skip` is `echo "$1" | grep -q '\[skip-contract\]'` under `set -o
pipefail`. grep -q exits at its first match; when the text is larger than
the pipe buffer, echo is still writing, gets EPIPE, and the pipeline
reports echo's failure instead of grep's match. On macOS, the 50 newest
messages at ab9b3d4 (57,700 bytes) never miss in 200 trials; the same text
repeated four times (230 KB) misses 50 of 50. On CI the 50-commit window of
the head ref includes main's history through d57a897's merge, v0.170.16's
release notes body among it.

So the check's documented escape fails exactly when recent commit messages
are long, which is the norm in this repo.

Done when the scan has no pipe that can lose a match, a test drives the
script with a log over 64 KB, and PR #89's sync check passes.

## log
- 2026-12-08T02:52Z created
- 2026-12-08T02:52Z open→doing — claimed by claude (7c031498-e8e3-4931-b087-47fedddf2953)
- 2026-12-08T03:25Z doing→done — verify exit 0 @ 1afe90c+2

## comments
- 2026-12-08T03:25Z [claude (7c031498-e8e3-4931-b087-47fedddf2953)] PR #89's run 47976486985 on 1afe90c (carries 0d3f6ab): conclusion success; its log reads 'OK: Contract test sync check passed.'
