---
name: string-config-coercion
version: "1.0.0"
discovered: 2026-12-22
languages: [python, javascript]
categories: [bug/logic, bug/config]
---

# String Config Coercion

## Description

A setting arrives as text (environment variable, command-line argument, INI value) and is converted by inference instead of being parsed. The conversion runs without an error and gives the wrong value, most often the opposite of what the user asked for.

**Truthiness as parsing:** `bool("0")`, `bool("false")` and `if getenv("X")` are all true, so a switch set to "off" turns the feature on.

**Type taken from the default:** a generic override layer converts with `type(default)(text)`. It fails for `bool`, and has nothing to go on when the default is `None`, so the raw string reaches code that expects a number.

**Conversion at import time:** a value that cannot be converted raises while the module loads, so one bad variable breaks every program that imports it.

Distinct from [silent-semantic-mismatch](silent-semantic-mismatch.md): there the language coerces between two typed values, here the program never defines what its text settings mean.

## Detection Heuristic

### Grep-based scan

```bash
# Python: truthiness of an environment variable
grep -rnE '(bool\(|if |not |and |or )(os\.)?(getenv\(|environ\.get\(|environ\[)' --include='*.py' .
```

```bash
# Python: converting with the type of a default
grep -rnE 'type\([A-Za-z_.]*default[A-Za-z_]*\)' --include='*.py' .
```

```bash
# JavaScript/TypeScript: truthiness of an environment variable
grep -rnE '(Boolean\(|if *\(|!|&& *|\|\| *)process\.env\.' --include='*.js' --include='*.ts' .
```

### Manual triage

1. For each text setting, what do `0`, `false`, `no`, the empty string and an unparseable value do?
2. Is a parameter whose default is `None` given a type from somewhere else?
3. Does the conversion run at import time, and is its error caught?

### LLM-based structured check

> "List every setting read from text. For each: which function turns it into a typed value, and what is the result for '0', 'false', '', and 'abc'? Flag settings where an 'off' spelling enables something, where a raw string reaches numeric code, or where a bad value raises on import."

## Indicators

- `bool(...)` or a bare `if` on an environment lookup
- One generic override helper for parameters of many types
- Documentation that says "set X=0 to disable" with no test for it

## Example

### Before (buggy)

```python
def override(params, prefix):
    for name, default in params.items():
        text = os.environ.get(prefix + name.upper())
        if text is not None:
            params[name] = type(default)(text)  # bool("0") is True; NoneType("5") raises
    return params
```

### After (fixed)

```python
FALSY = {"", "0", "false", "no", "off"}

def override(params, parsers, prefix):
    for name in params:
        text = os.environ.get(prefix + name.upper())
        if text is None:
            continue
        try:
            params[name] = parsers[name](text)  # bool: lambda s: s.lower() not in FALSY
        except ValueError:
            warnings.warn(f"{prefix}{name.upper()}={text!r} ignored")
    return params
```

## Related Patterns

- [silent-semantic-mismatch](silent-semantic-mismatch.md) — coercion between typed values
- [missing-edge-case-handling](missing-edge-case-handling.md) — empty and malformed settings are edge cases
- [import-time-optional-integration](import-time-optional-integration.md) — other work done while a module loads
