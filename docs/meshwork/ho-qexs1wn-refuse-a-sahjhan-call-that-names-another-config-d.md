---
id: ho-qexs1wn
title: Refuse a sahjhan call that names another config directory
status: open
category: fixes
parent: ho-zbavnmz
discovered-from: ho-t3xyg02
relates: [ho-2ahqnhv]
verify: contains tests/test_contract_commands.py /def test_[a-z0-9_]*foreign_config_dir/
docs:
  - docs/ARCHITECTURE.md#enforcement-hooks
seq: 15
created: 2026-12-24T01:35Z
---

The Bash guard reads past `--config-dir` to the subcommand
(`_extract_sahjhan_subcmd`, `_VALUE_FLAGS` in `_sahjhan_bootstrap.py`) and never
looks at its value. An agent can copy `enforcement/` somewhere it may write,
take the gates out, and run its own audit against the copy:

    cp -R "$CLAUDE_PLUGIN_ROOT/enforcement" /tmp/cfg      # guard: allow
    sahjhan --config-dir /tmp/cfg transition converge     # guard: allow

The engine does not stop it either. A run ledger carries no config seal (the ask
to sahjhan beside this), so the copy is accepted. Proven on 0.29.0 and 0.29.1
with a copy that adds a gateless transition: `idle -> fix_loop`, exit 0.

The guard refuses a `sahjhan` call whose `--config-dir` does not resolve to the
plugin's own `enforcement/`. Forms to cover: `--config-dir X`,
`--config-dir=X`, `$CLAUDE_PLUGIN_ROOT` spelled both ways, a relative path, a
symlink, a value set earlier on the line. An unresolvable value is refused. A
call with no `--config-dir` keeps today's behaviour. The two hooks' own calls
are subprocesses and never reach the guard. Check what `docs/` and the skill
files teach first: every taught form has to pass.

Done when a hook_e2e test drives the guard with a foreign config dir and finds
it refused, and with each taught form and finds it allowed.

## log
- 2026-12-24T01:35Z created
