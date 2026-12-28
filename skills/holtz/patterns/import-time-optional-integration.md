---
name: import-time-optional-integration
version: "1.0.0"
discovered: 2026-12-22
languages: [python, javascript]
categories: [bug/integration, design/coupling]
---

# Import-Time Optional Integration

## Description

A convenience module calls into an optional integration while it is being imported: it registers a hook, patches a library or creates a client. The import then needs a dependency which the package does not declare as required, so users who never use that integration get an import error, and everyone else pays for its side effects.

It goes unnoticed because development and CI environments have every optional package installed.

## Detection Heuristic

### Import without optional packages

```bash
# Python: standard library plus your package only (edit PKG); each line is a module that needs more
PKG=yourpackage; python3 -I -S - "$PKG" <<'PY'
import importlib, pathlib, sys
sys.path.insert(0, '.')
for path in sorted(pathlib.Path(sys.argv[1]).rglob('*.py')):
    parts = path.with_suffix('').parts
    name = '.'.join(parts[:-1] if parts[-1] == '__init__' else parts)
    if parts[-1] != '__main__':
        try:
            importlib.import_module(name)
        except Exception as e:
            print(f'{name}: {type(e).__name__}: {e}')
PY
```

### Structural check

```bash
# Python: calls made by a module at import time
python3 - $(find . -name '*.py' -not -path '*/test*') <<'PY'
import ast, sys
for path in sys.argv[1:]:
    for node in ast.parse(open(path, encoding='utf-8').read()).body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            print(f'{path}:{node.lineno}: {ast.unparse(node)}')
PY
```

### Manual triage

1. For each module that fails to import: is its dependency declared as required, or is the module the integration itself?
2. For each call at import time: does the callee import something optional, or change another library?
3. Does an umbrella module that re-exports everything fail because of one integration?

### LLM-based structured check

> "For each module a user imports by name: list what runs at import time. For each call, does it need a package that is not a declared dependency, or change global state? Flag modules whose main purpose does not need that package."

## Indicators

- `register()`, `patch()` or `init()` at the top level of a convenience module
- Import errors reported only by users with a minimal installation
- No CI job that installs the package without extras

## Example

### Before (buggy)

```python
# mypackage/everything.py
from .core import Client
from .dataframes import register

register()   # imports an optional library: `import mypackage.everything` fails without it
```

### After (fixed)

```python
# mypackage/everything.py
from .core import Client
from .dataframes import register

try:
    register()
except ImportError:   # the optional library is not installed
    pass
```

## Related Patterns

- [implicit-ordering-dependency](implicit-ordering-dependency.md) — import order that matters
- [string-config-coercion](string-config-coercion.md) — settings converted at import time
- [dead-code-latent-path](dead-code-latent-path.md) — the path without the package is never exercised
