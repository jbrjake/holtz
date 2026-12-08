---
id: ho-75nbkaf
title: Make post-commit's badge edits work under GNU sed
category: fixes
seq: 0
relates: [ho-e4ek1jq]
verify: lacks git-hooks/post-commit /sed -i ''/
docs:
  - CLAUDE.md#running-tests
status: done
created: 2026-12-08T01:37Z
---
CI run 47961392229 (dev at 68afbbe, ubuntu-26.04) failed three tests in
tests/test_commit_msg_hook.py::TestCoverageBadge:
test_fresh_database_moves_the_coverage_badge,
test_without_include_a_non_python_edit_moves_the_coverage_badge and
test_a_fractional_total_rounds_as_the_report_does. Each found the fixture
README's badge still at 90% where it expected 75% or 88%. The two tests that
expect the badge to stay unchanged passed. All of TestCoverageBadge passes on
macOS: the pre-release check at 68afbbe ran it under --cov.

git-hooks/post-commit edits README.md with `sed -i '' "s/…/…/" "$README"`
(test badge, line 40; coverage badge, line 75). That is BSD sed's spelling.
GNU sed reads `''` as the script and the s-expression as a file name, so
README.md is left unchanged. The hook still sets NEEDS_AMEND and prints
"updated … badge".

TestCoverageBadge was added in 01b7511 (2026-10-28), after v0.170.16, so this
was the first CI run that executed it. The `sed -i ''` lines date from
64494f5 (2026-04-14): the badge update has never worked on Linux.

Done when both edits work under BSD and GNU sed, and TestCoverageBadge passes
on CI.

## log
- 2026-12-08T01:37Z created
- 2026-12-08T01:42Z open→doing — claimed by claude (7c031498-e8e3-4931-b087-47fedddf2953)
- 2026-12-08T02:12Z doing→done — verify exit 0 @ e060ca7+3

## comments
- 2026-12-08T02:12Z [claude (7c031498-e8e3-4931-b087-47fedddf2953)] CI run 47966943196 on dev at e060ca7 (carries 1162c79): conclusion success; TestCoverageBadge passed on ubuntu-26.04.
