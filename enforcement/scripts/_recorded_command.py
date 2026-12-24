#!/usr/bin/env python3
"""What the four recorded commands agree on, in one place.

`verify_suite.py`, `pattern_round.py`, `stale_sweep.py` and
`hardening_batch.py` each print an evidence line that a PostToolUse courier
turns into a ledger entry. Each carries a recognizer — `record_scope_of`,
`siblings_of`, `verdicts_of`, `module_of_command` — that decides whether a Bash
line *is* that command, and each returns `None` when it is not.

Items 34 and 28 are four instances of one thing that `None` cannot say. It
collapses two cases a run needs told apart:

* the line is `git status`, and there is nothing to report;
* the line names this very script and asks it to record, in a shape the
  recognizer refuses — so the agent believes it recorded something, the courier
  exits 0, and nothing was written. The gate that needed the evidence blocks
  later, with no connection back to this moment.

The second is the whole defect: **silence is the bug**, not the refusal. The
refusals are all deliberate — `--cwd` would attach another project's board to
this ledger, a chained segment would let arbitrary work ride the one Bash line
whose success becomes a ledger entry, and a wrapper in front of the interpreter
is a shape the recognizer cannot parse at all. Every one of them should say so.

Two halves live here so the four cannot drift apart on either:

* `looks_like_a_record` — the discriminator a courier uses to decide between
  silence and a warning;
* `refuse_cwd_with_record` — the CLI-side half, so a recorded command carrying
  `--cwd` fails at the parser instead of exiting 0 and recording nothing. A
  script's own argument parser refusing exactly what its courier refuses is
  what makes the second case above rare rather than routine.
"""
from __future__ import annotations

import argparse
import os
import re
import shlex
import sys
from collections.abc import Callable
from types import ModuleType

#: How a recorded command may be launched. Deliberately not widened to
#: `poetry run` / `uv run` / `conda run` / a venv shim: those put a wrapper in
#: `tokens[0]` and shift the script into `tokens[2]`, and the space of wrappers
#: is not enumerable. The scripts do not need the project's interpreter anyway
#: — `verify_suite.py` runs the suite under an in-tree venv or `$HOLTZ_PYTHON`,
#: which is exactly the seam for a project whose tests only run under one. So the taught
#: spelling is the supported one, and `looks_like_a_record` is what makes any
#: other spelling loud instead of silent.
INTERPRETERS = frozenset({"python", "python3", "py"})

CWD_HELP = "target project directory (diagnostic; not accepted with --record)"


def _tokens(command: str) -> list[str]:
    """The line's words, falling back to a naive split on an unbalanced quote.

    A courier must be able to decide "is this mine" on text it cannot parse —
    an unclosed quote is one of the shapes that reaches the recognizer's `None`
    path, so raising here would restore the silence this module exists to end.
    """
    try:
        return shlex.split(command)
    except ValueError:
        return command.split()


def _reader() -> ModuleType:
    """``enforcement/hooks/_shell_norm``, which reads a Bash line as bash does."""
    hooks = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks")
    if hooks not in sys.path:
        sys.path.insert(0, hooks)
    import _shell_norm  # noqa: PLC0415

    return _shell_norm


def _the_run(command: str, script_tail: str) -> str | None:
    """The command of this line that names ``script_tail`` and asks it to record.

    A heredoc's body is left out: a note that quotes the command does not run it.
    """
    for segment in _reader().shell_segments(command, heredoc_bodies=False):
        tokens = _tokens(segment)
        if "--record" in tokens and any(t.endswith(script_tail) for t in tokens):
            return str(segment)
    return None


def looks_like_a_record(command: str, script_tail: str) -> bool:
    """Does this Bash line name ``script_tail`` and ask it to record?

    The question a courier asks *after* its recognizer has already said `None`,
    to choose between exiting quietly and warning. Deliberately looser than the
    recognizer — the shapes worth warning about are precisely the ones the
    recognizer cannot parse.

    ``--record`` is required as well as the path so that reading, editing or
    staging one of these scripts is not mistaken for running it: `git add
    enforcement/scripts/stale_sweep.py` names the script and asks it for
    nothing.
    """
    return _the_run(command, script_tail) is not None


#: ``VAR=value`` words in front of a command, with the blanks after them.
_ENV_PREFIX = re.compile(r"""(?:\w+=(?:"[^"]*"|'[^']*'|[^\s"'])*\s+)*""")
_REDIRECT = re.compile(r"\s*(?:&|\d*)>>?(?:&\d+|\s*[^\s&|;]+)")


def _fault(command: str, run: str) -> str:
    """What keeps this line's record from being taken."""
    reader = _reader()
    into = reader.piped_into(command, run)
    if into is not None:
        return f"its output is piped into `{into}`"
    words = reader.shell_words(run, redirects=True)
    if any(
        isinstance(word, reader.Redirect) and ">" in word and not target.isdigit()
        for word, target in zip(words, [*words[1:], ""], strict=True)
    ):
        return "its output is redirected"
    if len(reader.shell_segments(command, heredoc_bodies=False)) > 1:
        return "other commands share its line"
    launcher = _tokens(run[_env_prefix(run):])[0]
    if os.path.basename(launcher) not in INTERPRETERS:
        return f"it is launched through `{launcher}`"
    return "it carries an argument the recorder does not take"


def _env_prefix(run: str) -> int:
    """How much of ``run`` is variable assignments before its command."""
    match = _ENV_PREFIX.match(run)
    return match.end() if match else 0


def _alone(run: str, script_tail: str) -> str:
    """``run`` as it has to be typed: same environment, script and arguments."""
    script = re.search(r"""(["']?)[^\s"']*""" + re.escape(script_tail) + r"\1", run)
    if script is None:
        return ""
    env = run[:_env_prefix(run)]
    return f"{env}python3 {_REDIRECT.sub('', run[script.start():]).strip()}"


def not_the_taught_form(
    event_label: str,
    taught: str,
    command: str,
    script_tail: str,
    recognise: Callable[[str], object],
) -> str:
    """The warning for a line that asked to record in an unrecognised shape.

    It offers the caller's own command without what was wrong. ``recognise`` is
    the courier's own test of a Bash line, so a line it would refuse again is not
    offered; the taught form is.
    """
    run = _the_run(command, script_tail) or command
    offered = _alone(run, script_tail)
    if recognise(offered) is None:
        offered = taught
    return (
        f"{event_label} NOT recorded: {_fault(command, run)}. It is recorded only "
        "when it runs alone on its own Bash line, launched with python3. "
        f"Run:\n    {offered}\n"
        "The suite already runs under an in-tree venv; for an interpreter outside "
        "the tree, set $HOLTZ_PYTHON in front of python3."
    )


def refuse_cwd_with_record(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    """Fail a recorded command that carries ``--cwd``, instead of ignoring it.

    Every recognizer refuses `--cwd`: the courier derives against the *event's*
    directory, so a recorded command pointed elsewhere would attach another
    project's board to this ledger. Accepting it at the CLI is what made that
    refusal silent — the script checked the board, printed its marker and
    exited 0, and the courier wrote nothing.

    Presence is what is refused, not the value, because that is what the
    recognizers refuse: `--cwd .` is as unparseable to them as `--cwd /other`.
    So `--cwd` defaults to `None` in each parser and means "not given".
    """
    if getattr(args, "record", False) and args.cwd is not None:
        parser.error(
            "--cwd cannot be combined with --record: the courier derives "
            "against the directory the command ran in and refuses a recorded "
            "command carrying this flag, so it would exit 0 and record "
            "nothing. Run it from the project directory instead."
        )
