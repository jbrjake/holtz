---
id: ho-xxytn34
title: "Read a program an interpreter takes on stdin, or accept that the script guard does not"
status: done
category: fixes
parent: ho-zbavnmz
discovered-from: ho-mhjja4c
verify: contains tests/test_bootstrap_read_guard.py /def test_[a-z0-9_]*stdin_program/
docs:
  - docs/ARCHITECTURE.md#enforcement-hooks
seq: 64
created: 2026-12-25T06:02Z
---

The script guard (`_script_path_from_command` in
`enforcement/hooks/_sahjhan_bootstrap.py`) reads a script outside the plugin and
refuses it when it names a protected path or cannot be read. It does not read a
program that reaches the interpreter another way. With `x.py` writing
`docs/holtz/STATUS.md`, all of these run:

- `python3 - < x.py`
- `cat x.py | python3`
- `python3 - <<'EOF'` with the write in the body

`python3 x.py` and `python3 < x.py` are refused.

146 distinct commands in the tqdm transcripts have the first shape. They run
probes from a scratch directory, and many write the probe earlier on the same
line, so the file does not exist yet when the guard looks. Refusing what cannot be
read would stop those.

One way: for the first shape, read the file when it exists and refuse only if it
names a protected path. For a heredoc, look for a protected path being opened for
writing, as `ho-vcsset2` does for source files.

Open, the owner's call: close it, or accept it. What else stands in the way has
not been checked: whether sahjhan's manifest catches a changed render, and whether
the sandbox denies the write.

Done when the three shapes are refused when they write a protected path and the
146 commands still run, or when the owner accepts the gap.

## log
- 2026-12-25T06:02Z created
- 2026-12-26T01:37Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-26T01:37Z doing→done — verify exit 0 @ de1b0bf+5

## comments
- 2026-12-26T01:22Z [claude (cab6a435-0819-4f94-abd6-012c3cb511f6)] Owner, 2026-12-26, in session. Told what was then checked (sahjhan rewrites a changed render at its next step; one forged ledger line breaks the hash chain and every later command refuses, so a run can be wrecked but no result faked) and that accepting it was recommended: chose "Close it": "Read the file or heredoc when there is one, and refuse if it writes a protected path."
