---
name: partial-transformation
version: "1.0.0"
discovered: 2026-12-22
languages: [python, javascript, go, java]
categories: [bug/logic]
---

# Partial Transformation

## Description

A function rescales, converts or re-bases some of a group of related values and not the others, then combines them. Each value looks right alone. What is computed from both kinds mixes units.

Typical forms: a multiplier applied to `current` and `limit` but not to `offset`, so `(current - offset) / elapsed` is wrong; a display unit used for the amounts but not for the rate beside them; a time zone or currency conversion that misses one field.

The defect hides because the transformation is optional, and because the missed value is often zero or has a neutral default. Tests that set one option at a time pass.

## Detection Heuristic

### Grep-based scan

```bash
# In-place rescaling: each hit is a transformation whose siblings need checking
grep -rnE '^[[:space:]]*[A-Za-z_.]+ *(\*=|/=)' --include='*.py' --include='*.js' --include='*.ts' --include='*.go' --include='*.java' .
```

### Manual triage

1. For each hit, list the values in the same unit that are used later in the function.
2. Is the same transformation applied to each of them before they are combined?
3. Are values computed from them (rate, difference, percentage, remaining time) computed after it, and formatted with the same options?
4. Test with every option set to a non-default value at the same time.

### LLM-based structured check

> "For each function that rescales or converts a value: list all variables in that unit, which of them are transformed and at which line, and each expression that combines two of them. Flag expressions that mix transformed and untransformed values, and formatting calls that leave out an option which their siblings get."

## Indicators

- `x *= scale` for some of a function's parameters
- A formatter called with a unit option for one field and with its default for another
- Tests that use one non-default option at a time, or an offset of zero

## Example

### Before (buggy)

```python
def summary(current, limit, offset, seconds, scale=1):
    current *= scale
    limit *= scale
    rate = (current - offset) / seconds      # `offset` is still unscaled
    return f"{current}/{limit} at {rate}/s"
```

### After (fixed)

```python
def summary(current, limit, offset, seconds, scale=1):
    current, limit, offset = (x * scale for x in (current, limit, offset))
    rate = (current - offset) / seconds
    return f"{current}/{limit} at {rate}/s"
```

## Related Patterns

- [silent-semantic-mismatch](silent-semantic-mismatch.md) — wrong results without an error
- [numeric-precision-exhaustion](numeric-precision-exhaustion.md) — another way for derived values to go wrong
