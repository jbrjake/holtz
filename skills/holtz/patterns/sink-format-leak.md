---
name: sink-format-leak
version: "1.0.0"
discovered: 2026-12-22
languages: [python, javascript]
categories: [bug/integration, bug/security]
---

# Sink Format Leak

## Description

Text prepared for one output is sent to another with different rules. Code written for a terminal gets a second destination (HTML, a chat message, a log file, a JSON field) and reuses the terminal string as it is.

**Control codes in a plain sink:** colours, cursor movement and carriage returns show up as garbage in a file or a message.

**Layout for the wrong width:** text cut or padded to the terminal's width is sent where no such limit exists.

**Unescaped text in markup:** a user's label with `<`, `&`, a backtick or an underscore breaks the message, is rejected by the remote parser, or injects markup (CWE-79 when the sink is a browser).

## Detection Heuristic

### Grep-based scan

```bash
# Markup sinks: is every interpolated value escaped?
grep -rnE '(innerHTML|HTML\(|parse_mode|mrkdwn|text/html|<(b|i|div|span|code)>)' --include='*.py' --include='*.js' --include='*.ts' .
```

```bash
# Terminal control codes: can the string reach a sink that is not a terminal?
grep -rnE '\\(x1b|033|u001b)\[' --include='*.py' --include='*.js' --include='*.ts' .
```

```bash
# Python: is there any escaping at all in the project?
grep -rnE '(html\.escape|escape\(|quote\()' --include='*.py' .
```

### Manual triage

1. List the sinks and, for each, its escaping rules and limits.
2. For each formatting function, which sinks receive its result?
3. Send a label containing `<b>&"'` + a backtick + `_*[` to every sink. Does it come out as typed?
4. Turn on colour and send the output to each sink that is not a terminal.

### LLM-based structured check

> "For each place where text leaves the program: what format does the sink expect, and where was the text formatted? Flag control codes or terminal-width layout sent to anything but a terminal, and user text placed in markup without that sink's escaping."

## Indicators

- A new output channel that subclasses or calls the terminal formatter
- Markup built with string formatting and no escape function near it
- "Can't parse entities" or similar rejections from a remote service

## Example

### Before (buggy)

```python
def send(message, client):
    line = render_for_terminal(message.label, width=terminal_width())
    client.post(text=f"`{line}`", parse_mode="Markdown")   # colour codes; a backtick breaks it
```

### After (fixed)

```python
def send(message, client):
    line = render_plain(message.label, width=None)
    client.post(text=f"`{escape_code_span(line)}`", parse_mode="Markdown")
```

## Related Patterns

- [silent-semantic-mismatch](silent-semantic-mismatch.md) — legal text with a different meaning at its destination
- [code-fence-unaware-parsing](code-fence-unaware-parsing.md) — the same confusion of literal and markup, on the reading side
- [incomplete-layer-isolation](incomplete-layer-isolation.md) — sinks that bypass the escaping layer
