---
id: ho-1cgn9je
title: Stop the script guard reading quoted text as an interpreter invocation
status: done
category: fixes
needs: [ho-hk7fpaw, ho-wn1ejgh]
discovered-from: ho-ra3qe4q
verify: contains tests/test_sahjhan_integration.py /s\|python probes\/7a\//
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f4-the-script-guard-misreads-interpreter-flags
seq: 38
created: 2026-10-27T23:47Z
---

Part 3 of ho-ra3qe4q (postmortem §F4), split out because it waits on ruling
ho-hk7fpaw. `sed 's|python probes/7a/|…|' notes.md` is refused as "unreadable
out-of-tree script 'probes/7a/'". The owner (`shell_segments`) cuts at the
`|` inside the quotes, so `python probes/7a/` arrives at
`_out_of_tree_script_block` as a segment of its own.

It is not fixable inside the guard without opening a bypass. Telling quoted
data from a command needs a quote reading. shlex's reading differs from
bash's on `$'…'`, on quotes nested in `$(…)`, and on backslashes, and an
agent can steer it. For example, `echo "$(echo "'")"; python3 /tmp/x.py`
leaves shlex inside a `'` that bash closed. A guard that skipped "quoted"
segments would then never read `/tmp/x.py`. The refusal fails closed and only
costs friction, so it stays until the owner rules on quote-aware
segmentation.

If ho-hk7fpaw rules for a quote-aware owner, the phantom segment never forms
and this closes with a test. If it rules against, this closes as won't-fix.

## log
- 2026-10-27T23:47Z created
- 2026-11-17T21:59Z open→done — verify exit 0 @ a72776f+2

## comments
- 2026-11-02T22:49Z [claude (e432dce2-574f-4c18-9029-34bacc380523)] ho-hk7fpaw is ruled (2026-11-02): "Make it quote-aware" — the fix for the quoted sed lands in _shell_norm.shell_segments as one bash-exact segmenter, not inside the script guard.
- 2026-11-17T21:59Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Closed by a72776f (ho-wn1ejgh): sed 's|python probes/7a/|…|' is one segment, so the script guard reads sed. TestQuotedTextIsNotAnInterpreterInvocation drives it through the hook from a target-project cwd, with controls that a real python3 of an unreadable script, including the steered "$(echo "'")"; python3 … form and one nested in $(…) or an if body, is still refused.
