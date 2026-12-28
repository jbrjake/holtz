---
name: drop-in-wrapper-divergence
version: "1.0.0"
discovered: 2026-12-22
languages: [python, javascript]
categories: [bug/contract, doc/drift]
---

# Drop-in Wrapper Divergence

## Description

A function is documented as the equivalent of a well-known API ("wrapper for", "use instead of"), but accepts less than that API or treats some arguments differently. Callers swap one for the other and get an error, or a different result with no error.

**Swallowed keyword:** the wrapper's `**kwargs` go to its own options, so a keyword of the wrapped API is rejected as unknown or silently ignored.

**Dropped on one branch:** an argument is honoured on the general path and forgotten on a fast path or a special input type.

**State not carried over:** a replacement object copies some attributes of the original and loses others.

**Frozen signature:** the wrapped API gained a keyword in a later version and the wrapper never learned it.

## Detection Heuristic

### Grep-based scan

```bash
# Find functions that claim to stand in for another API
grep -rniE '(equivalent (of|to)|drop-in|wrapper (for|around|of)|instead of|same (signature|arguments) as)' --include='*.py' --include='*.js' --include='*.ts' .
```

### Structural check

```bash
# Python: keywords of the wrapped API which the wrapper does not name (edit the two imports)
python3 - <<'PY'
from inspect import signature
from itertools import accumulate as wrapped   # the API
from itertools import chain as wrapper        # its stand-in
def names(func):
    try:
        return set(signature(func).parameters)
    except ValueError:
        return {'(no signature: read the docs)'}
print(sorted(names(wrapped) - names(wrapper)))
PY
```

### Manual triage

1. Does each documented keyword of the wrapped API reach it, or raise an error that says so?
2. Run both on the same inputs, with every keyword, an empty input and each special-cased type. Are results and exceptions the same?
3. If an object is replaced, which of its attributes are not copied?

### LLM-based structured check

> "For each function documented as an equivalent of another API: list every parameter of that API and trace what the wrapper does with it on each branch. Flag parameters that are ignored, rejected or routed elsewhere, and attributes lost when an object is replaced."

## Indicators

- `**kwargs` forwarded to the wrapper's own options, not to the wrapped call
- A special case for one input type that returns early
- Tests that call the wrapper with positional arguments only

## Example

### Before (buggy)

```python
def logged_enumerate(items, start=0, **log_options):
    """Equivalent of builtin `enumerate`."""
    if isinstance(items, Matrix):
        return log(items.indexed(), **log_options)   # `start` is ignored
    return enumerate(log(items, **log_options), start)
```

### After (fixed)

```python
def logged_enumerate(items, start=0, **log_options):
    """Equivalent of builtin `enumerate`."""
    if isinstance(items, Matrix):
        return ((i + start, x) for i, x in log(items.indexed(), **log_options))
    return enumerate(log(items, **log_options), start)
```

## Related Patterns

- [doc-spec-drift](doc-spec-drift.md) — the claim of equivalence is a documented contract
- [dual-parser-divergence](dual-parser-divergence.md) — two implementations of one behaviour drift apart
- [incomplete-layer-isolation](incomplete-layer-isolation.md) — a layer that covers only part of what it stands for
