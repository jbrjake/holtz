---
id: ho-ke67p9v
title: Run the PR-only contract sync check in pre-release-check.sh
status: done
category: fixes
verify: "all(contains scripts/pre-release-check.sh /check_contract_test_sync\\.sh/, exists tests/test_pre_release_check.py)"
docs:
  - CLAUDE.md#cutting-a-release
seq: 1
created: 2026-12-08T03:28Z
---

Owner, 2026-12-07, in session: "yes it should run the pr only check too".

.github/workflows/ci.yml runs `bash scripts/check_contract_test_sync.sh`
only on pull_request, and scripts/pre-release-check.sh does not run it. The
v0.170.51 release lost a CI round to it: the push run was green, and the
release PR failed the check (skill files changed since v0.170.16, no
contract-test change).

pre-release-check.sh runs the check through run_check, against main and
HEAD's own commit log, as the PR run does against the PR head. A test
reads ci.yml and fails if any script a CI step runs is missing from
pre-release-check.sh's run_check lines, so a step added to CI later cannot
be missed the same way.

## log
- 2026-12-08T03:28Z created
- 2026-12-08T03:28Z open→doing — claimed by claude (7c031498-e8e3-4931-b087-47fedddf2953)
- 2026-12-08T03:31Z doing→done — verify exit 0 @ 686ee8a+1

## comments
- 2026-12-08T03:31Z [claude (7c031498-e8e3-4931-b087-47fedddf2953)] Landed in 686ee8a: pre-release-check.sh runs check_contract_test_sync.sh as 'Contract Test Sync'; tests/test_pre_release_check.py RED on the unmodified script, green after; against a temporary base ref at 32d6e19 the step fails at d57a897 and passes at 1afe90c, as CI's PR runs did.
