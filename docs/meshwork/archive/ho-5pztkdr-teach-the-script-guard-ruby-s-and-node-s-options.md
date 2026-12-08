---
id: ho-5pztkdr
title: Teach the script guard ruby's and node's options that take an argument
status: done
category: fixes
discovered-from: ho-ra3qe4q
verify: "all(contains tests/test_sahjhan_integration.py /ruby -r/, contains tests/test_sahjhan_integration.py /node -r/)"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f4-the-script-guard-misreads-interpreter-flags
seq: 37
created: 2026-10-27T23:47Z
---

Found while doing ho-ra3qe4q, which taught `_script_path_from_command` the
argument-taking options of python and bash/sh (`_OPTION_ARGS`, from each
one's `--help`). ruby and node, the other two `_SCRIPT_INTERPS`, still read
an option's argument as the script. That is a bypass as well as a false
block. Run on this machine (ruby 2.6.10, node v24.21.0):

```
ruby -r /x/benign.rb /x/real.rb   -> prints "benign" then "REAL RUBY RAN"
node -r /x/benign.js /x/real.js   -> prints "benign" then "REAL NODE RAN"
_script_path_from_command(…)      -> benign.rb / benign.js
```

The guard reads the decoy. An in-tree decoy is trusted unread, and the real
script runs unchecked.

ruby takes a separate argument after `-r`, `-I`, `-C` and `-E` (its `--help`
shows the glued forms). node's `--help` lists 64 options that take a value
(`-r/--require`, `--import`, `-C/--conditions`, `--loader`, …), and that list
moves with node releases. A hand-copied table will drift. Decide how the
table stays true before building one. `-p/--print` also evaluates code like
`-e`, and `_INTERP_INLINE_FLAGS` does not list it.

Shape: `TestOptionsThatTakeAnArgument` in tests/test_sahjhan_integration.py.
A hostile script after `-r <in-tree file>` is blocked, and a harmless one
after each option is allowed, run from the audited project's cwd. RED first.

## log
- 2026-10-27T23:47Z created
- 2026-11-17T22:45Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-17T23:14Z doing→done — verify exit 0 @ 716ab99+1

## comments
- 2026-11-17T22:38Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Owner ruled 2026-11-17 (session 6c8e018e) on how the table stays true: "sure", to the proposal of a hand-written table for ruby and node plus a test that compares it with each installed interpreter's --help and fails when they differ (skipped where the interpreter is absent).
- 2026-11-17T22:58Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Owner re-ruled 2026-11-17 (session 6c8e018e, AskUserQuestion) on how the table stays true, after ruby's --help was measured to misstate options (-F shown with a value but reads one only glued; -X consumes and is unlisted; --jit-verbose/max-cache/min-calls take only =): "Measure, don't read help". The test runs each installed interpreter on two marker scripts for every option its --help lists and checks which consume the next word against the table; on CI it fails until the table covers CI's versions, naming each option. Measured here: ruby 2.6.10 consumes after -C -E -I -r -X and --encoding --external-encoding --internal-encoding --enable --disable --dump (-e inline); node 24.21.0 consumes after all 65 --opt=... options in --help plus -r and -C (-e/--eval, -p/--print inline).
- 2026-11-17T23:14Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Closed by 716ab99: ruby and node tables measured by running each interpreter, per the owner's 'Measure, don't read help'; TestTheOptionTablesMatchTheInterpreters re-measures the installed ones. Expected to fail on CI until CI's ruby/node versions are measured. Filed from it: ho-4yjyr8b (ruby -C/-X move the script's directory).
