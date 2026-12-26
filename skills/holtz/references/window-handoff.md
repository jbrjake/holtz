# Window Handoff

`docs/holtz/HANDOFF.md` is what one context leaves the next. Sahjhan renders it from the ledger at every transition. Read it after each `/clear`, before the worklist.

It holds:

- the state, how many lenses are complete, the next one that is not, and the last sweep started
- the last finding ids used
- what the last window closed and filed, and which findings were started and not closed
- open CRITICAL and HIGH findings, the first ten, and how many MEDIUM and LOW are open
- the last fifteen decisions

## Record a decision

When you settle something the ledger does not show and the next context would otherwise have to work out again, record it as it happens, in one line of at most 300 characters:

```bash
sahjhan --config-dir "$CLAUDE_PLUGIN_ROOT/enforcement" event decision --field project=<project> --field run=N --field auditor=holtz --field text="<decision>"
```

Record a design a fixer has to follow, a known limit you chose not to file, or a commit that is waiting to be merged and why. Name the finding or commit it is about. To change one, record the new decision; the newest is listed first.

Do not record what is in the list above, or what a fix did. Do not write a handoff file of your own.
