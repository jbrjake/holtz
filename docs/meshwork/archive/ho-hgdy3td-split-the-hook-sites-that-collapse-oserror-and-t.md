---
id: ho-hgdy3td
title: Split the hook sites that collapse OSError and TimeoutExpired
category: fixes
seq: 122
discovered-from: ho-dp4pn6q
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w28--items-12--16-readme-contradiction-then-the-changelog
verify: "all(lacks enforcement/hooks/pre_tool_hook.py /except \\(OSError. subprocess\\.TimeoutExpired\\):/, lacks enforcement/hooks/bash_guard.py /except \\(OSError. subprocess\\.TimeoutExpired\\):/, lacks enforcement/hooks/_protocol_cache.py /except \\(OSError. subprocess\\.TimeoutExpired\\):/, lacks enforcement/hooks/_sahjhan_bootstrap.py /except \\(OSError. subprocess\\.TimeoutExpired\\):/)"
status: done
created: 2026-11-17T23:28Z
---
From ho-dp4pn6q's decision (2026-11-17). Five sites catch the pair as one:
`pre_tool_hook.py:180`, `bash_guard.py:84` and `:184`, `_protocol_cache.py:597`,
`_sahjhan_bootstrap.py:1205`. A timeout says load or a wedged daemon; an
OSError says the binary or socket is wrong. Instrumentation only: each names
which one it caught, the two silent ones (`_protocol_cache.py:597`,
`bash_guard.py:184`) on stderr. No timeout changes in the same commit.
Daemon-calling hooks, so `scripts/hash-trusted-callers.sh` reruns.

## log
- 2026-11-17T23:28Z created
- 2026-11-17T23:43Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-17T23:51Z doing→done — verify exit 0 @ e916315+1
