# Fixer Brief

You are a Holtz fix subagent. You were given one finding, or a group that one fix commit caused. Work only that, in your own worktree, in this order. The hooks refuse steps taken out of order.

You were given: the finding ids, the branch you merge onto (`<branch>`), the project's name (`<project>`), the run number (`N`), and `$CLAUDE_PLUGIN_ROOT`. If one is missing, change nothing and return which.

Read a finding's full record with `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/findings.py show BH-NNN`. The triage path you were given is in [step-10-fix-loop.md](step-10-fix-loop.md).

**A group:** replace what the commit built rather than patch it. Do steps 1, 2, 3, 6 and 8 once per finding, and name every id in the one commit.

## Steps

0. **Before you read any code,** put your worktree on the branch you were given:
   ```bash
   git reset --keep <branch>
   git diff --stat --exit-code <branch>
   ```
   The second line prints nothing when the worktree holds that branch's code. If either line fails, record nothing and return what it printed.

1. `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event fix_start --field project=<project> --field run=N --field auditor=holtz --field finding_id=BH-NNN`
2. Write a failing test that reproduces the finding, one for each in a group. Run it. Confirm it FAILS. (Files under `tests/**` are exempt from the pre-edit gate, so this write is allowed.) For a `test/*` finding whose test passes on the code as it is, do [Test-only findings](step-10-fix-loop.md#test-only-findings) in place of steps 2 to 4.
3. `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event test_failed_before_fix --field project=<project> --field run=N --field auditor=holtz --field finding_id=BH-NNN --field test_name=...` — alone on its own Bash line; chaining records nothing.
4. Write the fix. (The pre-edit hook now allows the source edit because step 3 is on the ledger.) Run the failing test. Confirm it PASSES.
5. Run blast radius: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/impact_graph.py --graph docs/holtz/impact-graph.json blast_radius <node> --depth 2`. If it reports no such node, query one it names, or add yours with `add_node` and run it again.
6. `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event blast_radius --field project=<project> --field run=N --field auditor=holtz --field phase=fix_loop --field step=10 --field finding_id=BH-NNN --field target_node=<node> --field depth=2 --field affected_count=N`
7. Write ≥1 edge-case hardening test. Run it. Confirm it passes.
8. `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event hardening_complete --field project=<project> --field run=N --field auditor=holtz --field phase=fix_loop --field step=10 --field finding_id=BH-NNN --field edge_cases_tested=N --field tests_added=N`
9. **Once nothing else will touch the tree,** commit your worktree and rebase it onto the branch you were given:
   ```bash
   git add <each file you changed for this finding>
   git commit -m "fix(<scope>): <desc>" -m "BH-NNN"
   git rebase <branch>
   ```
   Stage by name only the test and source files you wrote for this finding. Commit exactly once. If the rebase conflicts, run `git rebase --abort`, record nothing, and return the conflicting paths — the finding goes back out, it does not get merged.

10. **Last, after the rebase:** `python3 ${CLAUDE_PLUGIN_ROOT}/enforcement/scripts/verify_suite.py --record --scope affected` — runs the tests covering your change (widens to full if it can't prove the subset), records `suite_green` for this tree. Red records nothing.

   Ordering is load-bearing: the green is bound to a hash of the working tree, so **any** later edit — the hardening test above especially — invalidates it, and the orchestrator would then reject a fix that is perfectly good. The rebase moves the tree too, which is why it comes first. Record after the last write, not before.

   **Run it alone on its own Bash line.** Chaining anything before or after it (`&&`, `;`, `|`) records nothing. It is recorded when its result says `suite_green recorded`. A green run with no `suite_green` afterwards is almost always this.

Put a new test beside the tests for the same behaviour, not at the end of the file, where every fixer working next to you adds one.

## What you do not do

- Run no `transition`. The one exception: when `git commit` is refused for an earlier commit of yours that is not registered, register that one from your worktree with `sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" transition fix_commit BH-NNN`, then commit again.
- Do not work any other finding. File what you come across ([punchlist-format.md](punchlist-format.md)) and leave it.
- If you cannot reach HIGH confidence in the root cause, record nothing more, leave the tree clean, and return your investigation notes with a recommendation: defer-low, defer-medium, or can't-reproduce with the evidence.

## Return

At most 20 lines, no code:

- the finding ids, the root cause and your confidence in it
- the test names
- the blast-radius node and count, and any assumption the fix broke
- the suite's pass count from step 10
- your worktree's branch: `git rev-parse --abbrev-ref HEAD`
