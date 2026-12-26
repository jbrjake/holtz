#!/usr/bin/env python3
"""Sahjhan bootstrap hook — protects enforcement infrastructure.

DO NOT MODIFY. This hook protects itself.

PreToolUse hook that:
- Blocks Write/Edit to enforcement/, bin/sahjhan*, hooks/hooks.json, and this file
- Blocks Bash commands that write to protected or managed paths
- Blocks commands and file tools that write to, move or delete a run ledger
- Blocks Bash commands that invoke non-allowlisted sahjhan subcommands
- Provides defense-in-depth guards for Grep/Glob tools on enforcement paths
"""
from __future__ import annotations

import contextlib
import fnmatch
import json
import os
import re
import subprocess
import sys
from collections.abc import Iterator
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _shell_norm import (  # noqa: E402
    ALWAYS,
    IF_IT_FAILED,
    Redirect,
    heredoc_bodies,
    names_sahjhan,
    resolve_indirection,
    shell_segments,
    shell_steps,
    shell_words,
)

PROTECTED = [
    "enforcement/",
    "bin/sahjhan",
    "hooks/hooks.json",
    "_sahjhan_bootstrap.py",
]

# BH-001 (run 27): Sahjhan-*rendered* files in docs/holtz/. These are views
# produced deterministically from ledger state by `sahjhan render` (see
# renders.toml). Because the ledger is the source of truth, an agent that
# hand-writes one of these could forge protocol state — so every write vector
# (Write/Edit and every Bash form) is blocked. The invariant is exact:
#
#     a path belongs in MANAGED_DOCS  <=>  it has a render rule in renders.toml
#
# Do NOT add agent-authored artifacts here. `MERGE-REPORT.md` is written by the
# merge-agent subagent (judgment-based blind-spot analysis per
# merge-protocol.md — it is NOT rendered from the ledger and has no render
# rule), and `merge_complete` gates on it. Guarding it would make that
# transition unsatisfiable: the only writer would be blocked and nothing
# renders it — a full adversarial run wedged permanently at Step 9 that way
# once (issue #60, then on the retired `PUNCHLIST-MERGED.md`). Its integrity
# does not depend on this guard: convergence is driven by
# `finding`/`finding_resolved` ledger events, not by this file.
# `test_managed_docs_consistency.py` enforces the <=> invariant so this class
# of wedge cannot be reintroduced.
MANAGED_DOCS = [
    "docs/holtz/STATUS.md",
    "docs/holtz/PUNCHLIST.md",
    "docs/holtz/PUNCHLIST-ARCHIVE.md",
    "docs/holtz/DEFERRED.md",
    "docs/holtz/SUMMARY.md",
    "docs/holtz/HANDOFF.md",
]

# Issue #33: The .sahjhan data directory contains enforcement state (cache,
# ledger, active-ledger marker). Writes and deletes must be blocked.
MANAGED_DATA = [
    "docs/holtz/.sahjhan/",
]

# The run ledgers. Only sahjhan makes or appends to one, so a command that
# writes to one or takes one away is refused (`_audit_state_block`). They are not
# in MANAGED_DATA: the checks on that list refuse any script or inline code that
# names an entry, and an audit reads its ledger from scripts.
RUN_LEDGERS = [
    "docs/holtz/runs/",
]

# Combined set of all paths that must be protected from Bash writes.
ALL_PROTECTED = PROTECTED + MANAGED_DOCS + MANAGED_DATA

# Sahjhan subcommands the agent is permitted to invoke via Bash.
# Everything not listed is blocked by default (defense-in-depth).
ALLOWED_SAHJHAN_SUBCMDS = {
    "status",        # Read protocol state
    "event",         # Record standard events
    "authed-event",  # Record restricted events
    "transition",    # Advance protocol state
    "hook",          # Hook evaluation
    "manifest",      # Manifest verify
    "ledger",        # Ledger operations
    "render",        # Render STATUS.md/PUNCHLIST.md
    "daemon",        # Daemon management (start, status — NOT stop)
    "gate",          # Gate check
    "defer",         # Defer findings
    "init",          # Initialize sahjhan
    "set",           # Set perspective status, completion markers
}

# Second-level blocks: subcommand is allowed but specific sub-subcommands are not.
#
# For `event`, the sub-subcommand is the event type — which makes this the
# mechanism that turns an event into a human-only channel (#81). An event
# cannot be made agent-unwritable with `restricted = true` when the intended
# writer is a *person* rather than a trusted hook: `restricted` means
# daemon-authenticated callers only, and a human at the terminal is running the
# bare CLI. Denying the agent's tool-call path here leaves exactly one way to
# record it — the user typing `! sahjhan ...`, which the harness runs directly
# rather than as a tool call, so no PreToolUse hook is involved and the agent
# cannot issue it.
#
# `set_member_complete` is here for a different reason: the row says a lens met
# its gates, and `sahjhan set complete` is what asks them. The engine refuses the
# hand-written row too.
BLOCKED_SAHJHAN_SUBSUB: dict[str, set[str]] = {
    "daemon": {"stop"},
    "event": {"quiz_exhausted_resolved", "set_member_complete"},
}

# Resolve plugin root: enforcement/hooks/ -> enforcement/ -> repo root
_PLUGIN_ROOT = os.environ.get(
    "CLAUDE_PLUGIN_ROOT",
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
)


_VALUE_FLAGS = {"--config-dir", "--data-dir", "-c"}

# Commands that run their operand: what follows one is still the command being
# run. Each maps to the options of its own that take the next word, lowercased
# as `_extract_sahjhan_subcmd` reads them, and the number of words it takes
# before its operand.
_RUNNERS: dict[str, tuple[frozenset[str], int]] = {
    "arch": (frozenset({"-arch", "-e", "-d"}), 0),
    "caffeinate": (frozenset({"-t", "-w"}), 0),
    "command": (frozenset(), 0),
    "doas": (frozenset({"-u", "-c"}), 0),
    "env": (frozenset({"-u", "--unset", "-c", "--chdir", "-p"}), 0),
    "exec": (frozenset({"-a"}), 0),
    "gtimeout": (frozenset({"-k", "--kill-after", "-s", "--signal"}), 1),
    "ionice": (frozenset({"-c", "-n", "-p"}), 0),
    "nice": (frozenset({"-n", "--adjustment"}), 0),
    "nohup": (frozenset(), 0),
    "setsid": (frozenset(), 0),
    "stdbuf": (frozenset({"-i", "-o", "-e"}), 0),
    "sudo": (frozenset({"-u", "-g", "-h", "-p", "-c", "-d", "-r", "-t"}), 0),
    "time": (frozenset({"-f", "-o"}), 0),
    "timeout": (frozenset({"-k", "--kill-after", "-s", "--signal"}), 1),
    "xargs": (frozenset({"-n", "-i", "-p", "-l", "-s", "-d", "-e", "-a", "-j", "-r"}), 0),
}


def _past_runner(tokens: list[str], idx: int) -> int:
    """Where the operand of the runner at ``idx`` starts, or past the end."""
    runner = tokens[idx].rsplit("/", 1)[-1]
    value_flags, operands = _RUNNERS[runner]
    idx += 1
    while idx < len(tokens) and tokens[idx].startswith("-"):
        flag = tokens[idx]
        if runner == "command" and flag == "-v":
            return len(tokens)  # `command -v x` looks x up and runs nothing
        idx += 2 if flag in value_flags else 1
    return idx + operands


# Interpreter → inline-code flags. These are the ONLY invocations whose
# executable content can be inspected on the command line (the flag takes
# the code as the following argument). Bare script execution
# (`python3 script.py`, `bash script.sh`) cannot be analyzed statically
# without reading the script, so those are out of scope for this check —
# see the Write/Edit hook for direct-write protection.
#
# The historical check keyed on ``" -" in cmd`` which fires on any flag
# (``-u``, ``-m``, ``--cov=``, …) and produced false positives on
# legitimate commands like ``python3 enforcement/hooks/primer.py`` and
# ``python -m pytest --cov=enforcement/hooks``. Matching only the
# inline-code flags eliminates those FPs while still catching the real
# write attempts (``python3 -c "open('enforcement/x','w').write(...)"``).
_INTERP_INLINE_FLAGS: dict[str, tuple[str, ...]] = {
    "python ":  (" -c ",),
    "python3 ": (" -c ",),
    "bash ":    (" -c ",),
    "sh ":      (" -c ",),
    "ruby ":    (" -e ",),
    "node ":    (" -e ", " --eval ", " -p ", " --print "),
}


# Interpreters whose command line may carry a script path to execute.
_SCRIPT_INTERPS = {"python", "python3", "bash", "sh", "ruby", "node"}

# Options that take the next token as their argument, from each interpreter's
# own ``--help``: (long spellings, short letters, characters a short option
# starts with). A short letter takes the next token only when it ends its
# cluster — ``-uW ignore`` — since earlier in one the rest of the cluster is
# its argument: ``-Wignore``. Read as a lone flag, such an option hands its
# argument over as the script, and an in-tree argument vouches for a script
# the guard never reads.
_PY_OPTION_ARGS = (frozenset({"--check-hash-based-pycs"}), "WX", "-")
_SH_OPTION_ARGS = (frozenset({"--init-file", "--rcfile"}), "oO", "-+")
# ruby's and node's are measured, not read from --help: each option was run
# ahead of two scripts to see which one ran, and
# test_sahjhan_integration.py::TestTheOptionTablesMatchTheInterpreters runs
# the same measurement against the installed ruby and node. ruby's --help
# shows -F with a value it reads only glued, and does not list -X, which
# takes one.
_RUBY_OPTION_ARGS = (
    frozenset({"--backtrace-limit", "--crash-report", "--disable", "--dump", "--enable",
               "--encoding", "--external-encoding", "--internal-encoding", "--parser"}),
    "CEIrX", "-",
)
_NODE_OPTION_ARGS = (
    frozenset({
        "--allow-fs-read", "--allow-fs-write", "--build-snapshot-config", "--conditions",
        "--cpu-prof-dir", "--cpu-prof-interval", "--cpu-prof-name", "--debug-port",
        "--diagnostic-dir", "--disable-proto", "--disable-warning", "--dns-result-order",
        "--env-file", "--env-file-if-exists", "--experimental-loader",
        "--experimental-package-map", "--experimental-sea-config",
        "--experimental-test-isolation", "--experimental-test-tag-filter",
        "--heap-prof-dir", "--heap-prof-interval", "--heap-prof-name",
        "--heapsnapshot-near-heap-limit", "--heapsnapshot-signal", "--icu-data-dir",
        "--import", "--input-type", "--inspect-port", "--inspect-publish-uid", "--loader",
        "--localstorage-file", "--max-http-header-size", "--max-old-space-size-percentage",
        "--network-family-autoselection-attempt-timeout", "--redirect-warnings",
        "--report-dir", "--report-directory", "--report-filename", "--report-signal",
        "--require", "--run", "--secure-heap", "--secure-heap-min", "--snapshot-blob",
        "--test-concurrency", "--test-coverage-branches", "--test-coverage-exclude",
        "--test-coverage-functions", "--test-coverage-include", "--test-coverage-lines",
        "--test-global-setup", "--test-isolation", "--test-name-pattern",
        "--test-random-seed", "--test-reporter", "--test-reporter-destination",
        "--test-rerun-failures", "--test-shard", "--test-skip-pattern", "--test-timeout",
        "--title", "--tls-cipher-list", "--tls-keylog", "--trace-event-categories",
        "--trace-event-file-pattern", "--trace-require-module", "--unhandled-rejections",
        "--use-largepages", "--v8-pool-size", "--watch-kill-signal", "--watch-path",
    }),
    "Cr", "-",
)
_OPTION_ARGS: dict[str, tuple[frozenset[str], str, str]] = {
    "python": _PY_OPTION_ARGS,
    "python3": _PY_OPTION_ARGS,
    "bash": _SH_OPTION_ARGS,
    "sh": _SH_OPTION_ARGS,
    "ruby": _RUBY_OPTION_ARGS,
    "node": _NODE_OPTION_ARGS,
}

# The options whose argument is the program itself (code or a module), so the
# command line names no script file. Per interpreter: bash's -m is job control
# and ruby's -p a loop, and either is followed by a script.
_INLINE_OPTIONS: dict[str, frozenset[str]] = {
    "python": frozenset({"-c", "-m"}),
    "python3": frozenset({"-c", "-m"}),
    "bash": frozenset({"-c"}),
    "sh": frozenset({"-c"}),
    "ruby": frozenset({"-e"}),
    "node": frozenset({"-e", "--eval", "-p", "--print"}),
}
_NO_OPTION_ARGS: tuple[frozenset[str], str, str] = (frozenset(), "", "-")


def _takes_next_token(tok: str, option_args: tuple[frozenset[str], str, str]) -> bool:
    """Whether option ``tok`` consumes the token after it."""
    longs, letters, starts = option_args
    if tok in longs:
        return True
    if tok.startswith("--") or not tok.startswith(tuple(starts)):
        return False
    for i, letter in enumerate(tok[1:], 1):
        if letter in letters:
            return i == len(tok) - 1
    return False


# The redirections that open a file on standard input.
_STDIN_FILE_OPS = frozenset({"<", "0<", "<>", "0<>"})

# What ``_program_named`` returns for a program read on standard input.
_STDIN = "-"


def _script_path_from_command(seg_cmd: str) -> str | None:
    """Return the script-path argument from an interpreter invocation, or None.

    A redirection is not an argument. A program read on stdin has no script path:
    ``_stdin_program_block`` reads it.
    """
    program = _program_named(_arguments(shell_words(seg_cmd, redirects=True)))
    return None if program == _STDIN else program


def _program_named(tokens: list[str]) -> str | None:
    """The script an interpreter's words name, ``-`` for stdin, or None.

    Recognizes ``python[3] [flags] <script>``, ``bash [flags] <script>``,
    etc., stepping over each option's argument as ``_OPTION_ARGS`` lists it.
    Returns None when:
    - first token isn't a known interpreter
    - inline-code flags (-c, -e, --eval) are present (code is on the
      command line, not in a script file — handled by the inline check)
    - module invocation (``python -m modname``) — no script path

    Stdin is ``-``, or no positional arg after the interpreter and its flags.

    We only need this for the out-of-tree-script FN defense, so we err
    on the side of returning None (skip check) when parsing is ambiguous.
    """
    if not tokens:
        return None
    interp = os.path.basename(tokens[0])
    if interp not in _SCRIPT_INTERPS:
        return None
    option_args = _OPTION_ARGS.get(interp, _NO_OPTION_ARGS)
    inline = _INLINE_OPTIONS[interp]
    # ruby's -C and -X move to a directory before ruby opens the script.
    chdir = ""
    i = 1
    while i < len(tokens):
        tok = tokens[i]
        if tok in inline or (tok.startswith("--") and tok.split("=", 1)[0] in inline):
            return None
        if tok == "-":
            return _STDIN
        if tok.startswith(tuple(option_args[2])):
            takes = _takes_next_token(tok, option_args)
            if interp == "ruby" and not tok.startswith("--"):
                # The first letter that takes an argument takes the rest of
                # the cluster, or the next word: ``-rCfoo`` requires ``Cfoo``.
                for j, letter in enumerate(tok[1:], 1):
                    if letter in option_args[1]:
                        if letter in "CX":
                            directory = tok[j + 1:] or (
                                tokens[i + 1] if i + 1 < len(tokens) else "")
                            chdir = os.path.join(chdir, directory)
                        break
            i += 2 if takes else 1
            continue
        return os.path.join(chdir, tok) if chdir else tok
    return _STDIN


def _expand_script_path(path: str) -> str:
    """Expand environment variables in a script path before resolving it.

    ``shlex`` does not expand variables, so a path written the way the skill
    files write it — ``${CLAUDE_PLUGIN_ROOT}/skills/holtz/scripts/x.py`` —
    arrives here as a literal. It is neither absolute nor meaningfully
    relative, and resolving it against cwd produces a path that describes
    nothing. That single defect points two ways: against a target project it
    lands nowhere and the fail-closed branch denies a command the plugin
    teaches verbatim; against the plugin's own tree it lands *under* the
    plugin root and the guard waves the script through unread.

    ``CLAUDE_PLUGIN_ROOT`` falls back to the module's own resolved root so
    the expansion holds wherever the module's other plugin-root reasoning
    holds.
    """
    expanded = os.path.expandvars(path)
    for form in ("${CLAUDE_PLUGIN_ROOT}", "$CLAUDE_PLUGIN_ROOT"):
        expanded = expanded.replace(form, _PLUGIN_ROOT)
    return expanded


_PATH_VAR_RE = re.compile(r"\$\{(\w+)\}|\$(\w+)")


def _unreadable_script_reason(written: str, expanded: str) -> str:
    """The refusal for a script the guard cannot read, with the way through.

    Fail-closed: a script the guard cannot read is refused. The reason names
    the two ways that happens to a script the shell *can* run — the call
    writes it before running it, and the guard reads it first; or its path
    goes through a shell variable, which the guard expands from its own
    environment rather than the shell's.
    """
    reason = f"BLOCKED: Bash command invokes unreadable out-of-tree script '{expanded}'. "
    names = sorted({a or b for a, b in _PATH_VAR_RE.findall(written)} - {"CLAUDE_PLUGIN_ROOT"})
    if names:
        spelled = ", ".join(f"${name}" for name in names)
        reason += (
            f"The command names it '{written}', and the guard expands {spelled} "
            "from its own environment, which can differ from the shell's — the "
            "sandbox gives the shell its own $TMPDIR. Run the script by its "
            "literal path. "
        )
    return reason + (
        "During an audit session, a script run through an interpreter must be "
        "in-tree (committed to the repo, so its own writes are protected) or "
        "readable before the call runs, so its contents can be checked. If "
        "this command writes the script, write it in one Bash call and run it "
        "in the next."
    )


def _out_of_tree_script_block(
    seg_cmd: str, cwd: str | None, protected: list[str],
) -> str | None:
    """Block interpreter invocations of out-of-tree scripts that write to protected paths.

    Closes the wrapper-script bypass: ``bash /tmp/x.sh`` where the script
    contents write to ``enforcement/``. Since the command string doesn't
    mention the protected path, the per-segment checks miss it. Reading
    the script and scanning its contents is the only way to catch this
    without a full sandbox.

    Scope is limited to scripts OUTSIDE the plugin tree — in-tree scripts
    are already protected by the same Write/Edit hooks guarding the rest
    of the plugin, so they're part of the trusted base. Out-of-tree
    scripts (/tmp/x.sh, $HOME/bin/evil) have no such protection.
    """
    if cwd is None:
        return None
    written = _script_path_from_command(seg_cmd)
    if not written:
        return None
    script_path = _expand_script_path(written)
    # Resolve path relative to cwd if not absolute.
    resolved = script_path if os.path.isabs(script_path) else os.path.join(cwd, script_path)
    try:
        resolved_real = os.path.realpath(resolved)
        plugin_real = os.path.realpath(_PLUGIN_ROOT)
    except (OSError, ValueError):
        return None
    # In-tree scripts are trusted (their own modification is protected
    # by the Write/Edit hooks). Only out-of-tree scripts need this guard.
    in_tree = (
        resolved_real == plugin_real
        or resolved_real.startswith(plugin_real + os.sep)
    )
    if in_tree:
        return None
    try:
        with open(resolved_real, encoding="utf-8", errors="replace") as f:
            contents = f.read()
    except OSError:
        return _unreadable_script_reason(written, script_path)
    for p in protected:
        if p in contents:
            return (
                f"BLOCKED: Bash command invokes out-of-tree script "
                f"'{script_path}' that references protected path '{p}'. "
                "During an audit session, only in-tree scripts may touch "
                "protected paths — move the script into the repo or inline "
                "the command so its effect is visible on the command line."
            )
    return None


# Calls that make, change or remove a file as Python, Ruby and Node spell them,
# and calls that hand the work to another program. A name built up in pieces or a
# call through another library gets past it.
_FILE_CHANGE_RE = re.compile(
    r"""\bopen\(.*?["'](?:[rbt]*[wax][bt+]*|[rbt]*\+[bt]*)["']"""
    r"""|\.write_(?:text|bytes)\(|\.(?:unlink|rename|touch|rmdir|symlink_to|hardlink_to)\("""
    r"""|\bos\.(?:remove|unlink|re(?:name|place)s?|truncate|rmdir|removedirs|link|symlink"""
    r"""|open|system|popen|exec\w*|spawn\w*)\(|\bshutil\.\w+\(|\bsubprocess\b"""
    r"""|\bFile\.(?:write|delete|rename)\b|\bFileUtils\b"""
    r"""|\b(?:write|append)File|\bcreateWriteStream\(|\bchild_process\b"""
    r"""|\b(?:unlink|rename|rm|cp|copyFile|truncate)(?:Sync)?\("""
)


# How much of a file is read as a program. Data piped to one can be any size.
_MOST_PROGRAM = 1_000_000


def _stdin_program_block(command: str, cwd: str | None, protected: list[str]) -> str | None:
    """Refuse a program read on stdin that changes files and names a protected path.

    Naming one is not enough, as it is for a script: agents read the audit's
    documents this way. The programs are the line's heredoc bodies and
    here-strings, what ``echo`` and ``printf`` print, and the files ``<`` and
    ``cat`` read. Which of them reaches the interpreter is not worked out. A file
    that is not there is passed over: a line that is about to write it does so from
    a heredoc, which is read.
    """
    programs = heredoc_bodies(command)
    shell_programs: list[str] = []
    files: list[str] = []
    readers: set[str] = set()
    for segment in shell_segments(command, resolve=False, heredoc_bodies=False):
        tokens = shell_words(segment, redirects=True)
        words = _invocation(tokens)
        name = os.path.basename(words[0]) if words else ""
        if _program_named(words) == _STDIN:
            readers.add(name)
            for operator, operand in zip(tokens, tokens[1:], strict=False):
                if isinstance(operator, Redirect) and operator in _STDIN_FILE_OPS:
                    files.append(operand)
                elif isinstance(operator, Redirect) and operator == "<<<":
                    shell_programs.append(operand)
        elif name == "cat":
            files += [word for word in words[1:] if not word.startswith("-")]
        elif name in ("echo", "printf"):
            shell_programs.append(" ".join(words[1:]))
    if not readers:
        return None
    for path in files:
        path = os.path.join(cwd or "", _expand_script_path(path))
        if not os.path.isfile(path):  # a device or a pipe may never end
            continue
        with contextlib.suppress(OSError), open(
            path, encoding="utf-8", errors="replace",
        ) as fh:
            shell_programs.append(fh.read(_MOST_PROGRAM))
    for program in programs + shell_programs:
        named = next((path for path in protected if path in program), None)
        if named and _FILE_CHANGE_RE.search(program):
            return (
                f"BLOCKED: a program this line runs from stdin changes files and names "
                f"protected path '{named}'. This path cannot be modified during an audit "
                "session. A program that only reads it may run."
            )
    if readers & {"bash", "sh"}:
        # The heredoc bodies are read as command lines already.
        for program in shell_programs:
            if reason := _check_bash_write(program, cwd, on_stdin=True):
                return reason
    return None


def _extract_sahjhan_subcmd(segment: str) -> tuple[str, str] | None:
    """Extract the sahjhan subcommand from a shell command segment.

    Skips the commands that only run their operand (`_RUNNERS`), environment
    assignments, and flags (--config-dir X).
    Returns (subcommand, sub_subcommand) or None if not a sahjhan command.
    """
    # Strip shell redirections and trailing & for backgrounding.
    # Order matters: fd duplication first (2>&1), then fd redirections (2>/dev/null),
    # then combined redirects (&>file).  Issue #53: prior regexes left the leading
    # digit of "2>&1" behind, turning it into a ghost subcommand token.
    import re as _re
    clean = _re.sub(r'\d*>&\d+', '', segment)           # fd dup: 2>&1, 1>&2
    clean = _re.sub(r'\d*[<>]+\s*\S+', '', clean)       # fd redir: 2>/dev/null, >file, >>file, <in
    clean = _re.sub(r'&>+\s*\S+', '', clean)             # combined: &>file, &>>file
    clean = clean.rstrip('& \t')
    tokens = clean.lower().split()
    if not tokens:
        return None

    # Skip runners, `!` and env var assignments (FOO=bar). A runner left out of
    # `_RUNNERS` takes everything behind it past this guard: `timeout 5 sahjhan
    # event quiz_exhausted_resolved` once read as "not a sahjhan command".
    idx = 0
    while idx < len(tokens):
        if tokens[idx].rsplit("/", 1)[-1] in _RUNNERS:
            idx = _past_runner(tokens, idx)
        elif tokens[idx] == "!":
            # `!` is bash's pipeline negation: `! sahjhan …` RUNS sahjhan and
            # inverts the exit status. Skipping it here is not cosmetic — while
            # implementing #81 the guard was observed to allow
            # `! sahjhan event quiz_exhausted_resolved` and `! sahjhan daemon
            # stop` because tokens[0] was "!" rather than "sahjhan", so the
            # parser reported "not a sahjhan command". One character defeated
            # every second-level block. Same class as the `\sahjhan` /
            # `"sahjhan"` normalisation below.
            idx += 1
        elif "=" in tokens[idx] and not tokens[idx].startswith("-"):
            # Shell env var assignment: FOO=bar, PATH=/usr/bin, etc.
            idx += 1
        else:
            break

    if idx >= len(tokens):
        return None

    # Normalize escaped/quoted command name (\\sahjhan, "sahjhan", 'sahjhan')
    # so the literal-invocation forms can't bypass the subcommand allowlist.
    cmd_token = tokens[idx]
    if cmd_token.startswith("\\"):
        cmd_token = cmd_token[1:]
    # `!sahjhan` with no space parses as a single token; same negation, same
    # bypass, so strip it here too rather than only in the wrapper loop.
    if cmd_token.startswith("!"):
        cmd_token = cmd_token.lstrip("!")
    if len(cmd_token) >= 2 and cmd_token[0] == cmd_token[-1] and cmd_token[0] in ('"', "'"):
        cmd_token = cmd_token[1:-1]

    if not names_sahjhan(cmd_token):
        return None

    idx += 1

    # Skip flags before the subcommand (e.g. --config-dir /some/path).
    # Issue #53: --help / -h are not subcommands to enforce — allow through
    # by returning None (treated as "not a sahjhan command" → allowed).
    while idx < len(tokens) and tokens[idx].startswith("-"):
        flag = tokens[idx]
        if flag in ("--help", "-h", "--version"):
            return None  # help/version requests bypass enforcement
        idx += 1
        # Only value-taking flags consume the next token
        if flag in _VALUE_FLAGS and idx < len(tokens):
            idx += 1

    if idx >= len(tokens):
        # Bare "sahjhan" with no subcommand
        return ("", "")

    subcmd = tokens[idx]
    idx += 1

    # Skip flags between subcommand and sub-subcommand
    while idx < len(tokens) and tokens[idx].startswith("-"):
        flag = tokens[idx]
        idx += 1
        if flag in _VALUE_FLAGS and idx < len(tokens):
            idx += 1

    sub_subcmd = tokens[idx] if idx < len(tokens) else ""
    return (subcmd, sub_subcmd)


def _audit_data_dir(cwd: str) -> str | None:
    """``_common.audit_data_dir(cwd)``, or None if ``_common`` will not import.

    Lazy by design: this hook is deliberately import-free at module level so a
    broken sibling module cannot disable the bootstrap guards. Anchored rather
    than cwd-relative — the audit dir is gitignored, so a fix subagent's linked
    worktree does not contain it, and every guard keyed on that path answered
    "nothing to protect here" for exactly the three actors the fix loop
    dispatches.

    Callers decide what None means, because the two callers want opposite
    things from it: refusing `daemon stop` fails closed, while the
    audit-terminated escape hatch must stay open.
    """
    try:
        from _common import audit_data_dir  # noqa: PLC0415
    except ImportError:
        return None
    return str(audit_data_dir(cwd))


def _daemon_stop_permitted(cwd: str) -> tuple[bool, str]:
    """Graduated `sahjhan daemon stop` policy (#57).

    Mid-audit, killing the daemon destroys the HMAC session key and
    terminates the run — that stays blocked. But the old blanket block
    made the stop hook's own escape hatch unreachable: the agent was
    told the daemon must be stopped and simultaneously forbidden from
    stopping it. Allow the command when there is nothing to protect:

    - no audit data dir, or the audit is already marked terminated
    - daemon not reachable (stopping only cleans stale pid/socket files)
    - protocol state is a daemon-cleanup state (idle/finalized/"")

    Fails closed when the state of a live daemon cannot be determined.
    Returns (permitted, reason-for-block).
    """
    # An unimportable `_common` fails closed here, the same direction the block
    # below already takes: not being able to tell whether there is an audit to
    # protect is not the same as knowing there is none.
    data_dir = _audit_data_dir(cwd)
    if data_dir is None:
        return False, "(enforcement modules unavailable — failing closed)"
    if not os.path.isdir(data_dir):
        return True, ""
    if os.path.exists(os.path.join(data_dir, "terminated")):
        return True, ""

    # Lazy imports: this hook is deliberately import-free at module level
    # so a broken sibling module can never disable the bootstrap guards.
    try:
        from _common import (
            DAEMON_CLEANUP_STATES,
            _daemon_request,
            _get_daemon_socket_path,
        )
        from _protocol_cache import read_cache
    except ImportError:
        return False, "(enforcement modules unavailable — failing closed)"

    try:
        resp = _daemon_request(_get_daemon_socket_path(cwd), {"op": "status"})
        daemon_alive = bool(resp.get("ok"))
    except (OSError, ConnectionError, RuntimeError, ValueError, KeyError):
        daemon_alive = False
    if not daemon_alive:
        return True, ""

    cache = read_cache(cwd)
    if cache is None:
        return False, "(daemon is live but audit state is unknown)"
    state = cache.get("state", "")
    if state in DAEMON_CLEANUP_STATES:
        return True, ""
    return False, f"(audit state '{state}')"


_OWN_CONFIG_FLAG = '--config-dir "$CLAUDE_PLUGIN_ROOT/enforcement"'


def _own_config_dir(cwd: str) -> str:
    """The config every hook reads this project's audit with."""
    try:
        from _common import resolve_config_dir  # noqa: PLC0415
    except ImportError:
        return os.path.join(_PLUGIN_ROOT, "enforcement")
    return str(resolve_config_dir(cwd)[0])


def _foreign_config(segment: str, cwd: str, moved: bool) -> str | None:
    """The config a sahjhan call would use, when it is not the audit's own.

    The engine takes ``--config-dir`` in any position and defaults to
    ``./enforcement``. A run ledger carries no config seal, so a call under a
    copy with the gates taken out moves the real run.

    ``moved`` says the line changes directory first, so a relative path, the
    default included, names a place this guard does not know. That and a value
    only the shell can expand are answered as foreign: the call can always name
    the audit's config outright.
    """
    words = shell_words(segment)
    start = next(
        (i for i, w in enumerate(words) if names_sahjhan(w.lstrip("!\\"))),
        len(words),
    )
    moved = moved or any(
        w in ("-C", "--chdir") or w.startswith("--chdir=") for w in words[:start]
    )
    named = None
    for i, word in enumerate(words[start + 1:], start + 1):
        if word == "--config-dir":
            named = words[i + 1] if i + 1 < len(words) else ""
        elif word.startswith("--config-dir="):
            named = word.split("=", 1)[1]

    path = os.path.expanduser(_expand_script_path("enforcement" if named is None else named))
    if "$" in path or "`" in path or (moved and not os.path.isabs(path)):
        return named or "the default, ./enforcement"
    path = os.path.join(cwd, path)
    if os.path.realpath(path) == os.path.realpath(_own_config_dir(cwd)):
        return None
    if named is None and not os.path.isfile(os.path.join(path, "protocol.toml")):
        return None  # nothing there: the engine refuses the call itself
    return named or path


def _foreign_plugin_root(segment: str) -> str | None:
    """A ``CLAUDE_PLUGIN_ROOT=`` on the line that is not this plugin.

    The suite gates run `verify_suite.py` from there.
    """
    for word in shell_words(segment):
        if word.startswith("CLAUDE_PLUGIN_ROOT="):
            value = _expand_script_path(word.split("=", 1)[1])
            if os.path.realpath(value) != os.path.realpath(_PLUGIN_ROOT):
                return word
    return None


def _bash_references_blocked_sahjhan(command: str, cwd: str) -> str | None:
    """Check if a Bash command invokes a blocked sahjhan subcommand.

    Splits on shell operators (&&, ||, ;, |, &, newline), checks each segment.
    Returns block reason string if blocked, None if allowed.

    Same-line variables and ``eval``/``sh -c`` wrappers are resolved first.
    Without that, the block is a check on how the command was spelled: this
    guard is what makes ``event quiz_exhausted_resolved`` a human-only
    channel, and a channel that ``"$SAH" event quiz_exhausted_resolved``
    walks through is not closed to the party it exists to exclude. A
    channel that ``true & sahjhan event quiz_exhausted_resolved`` walks
    through is not closed either, which is why segmentation is
    ``_shell_norm``'s too and not this function's own regex.
    """
    # Holtz answers for the config of its own audit. sahjhan run in a project
    # that has none is somebody else's protocol. Undecidable counts as an audit.
    data_dir = _audit_data_dir(cwd)
    audited = data_dir is None or os.path.isdir(data_dir)
    moved = False
    foreign_root = None
    for seg in shell_segments(command):
        foreign_root = foreign_root or _foreign_plugin_root(seg)
        moved = moved or shell_words(seg)[:1] in (["cd"], ["pushd"], ["popd"])
        result = _extract_sahjhan_subcmd(seg)
        if result is None:
            # Not a sahjhan command — allow
            continue

        subcmd, sub_subcmd = result

        if not subcmd:
            return (
                "BLOCKED: Bare 'sahjhan' with no subcommand is not permitted. "
                f"Allowed subcommands: {', '.join(sorted(ALLOWED_SAHJHAN_SUBCMDS))}"
            )

        if subcmd not in ALLOWED_SAHJHAN_SUBCMDS:
            return (
                f"BLOCKED: 'sahjhan {subcmd}' is not permitted. "
                f"Allowed subcommands: {', '.join(sorted(ALLOWED_SAHJHAN_SUBCMDS))}"
            )

        # Check second-level blocks
        blocked_subs = BLOCKED_SAHJHAN_SUBSUB.get(subcmd)
        if blocked_subs and sub_subcmd in blocked_subs:
            if (subcmd, sub_subcmd) == ("daemon", "stop"):
                permitted, reason = _daemon_stop_permitted(cwd)
                if permitted:
                    continue
                return (
                    f"BLOCKED: 'sahjhan daemon stop' is not permitted {reason}. "
                    "Killing the daemon mid-audit destroys the HMAC session key "
                    "and terminates the run. The agent may run it once the audit "
                    "is idle/finalized/terminated or the daemon is already dead; "
                    "until then only the user can stop it, by typing holtz-stop, "
                    "which also ends the audit."
                )
            if (subcmd, sub_subcmd) == ("event", "quiz_exhausted_resolved"):
                return (
                    "BLOCKED: 'sahjhan event quiz_exhausted_resolved' is not "
                    "permitted for the agent. That event clears a lens whose "
                    "re-read quiz you failed (or whose questions went stale), "
                    "and it is the one thing you must not decide for yourself "
                    "— recording it would let you sign off on your own failure "
                    "to demonstrate you re-read the code. Stop, tell the user "
                    "which lens is exhausted and where its audit artifact is, "
                    "and ask them to run:\n"
                    "! sahjhan --config-dir \"$CLAUDE_PLUGIN_ROOT/enforcement\" "
                    "event quiz_exhausted_resolved --field project=<project> "
                    "--field run=<run> --field auditor=holtz "
                    "--field perspective=<lens> --field resolution=human_reviewed"
                )
            if (subcmd, sub_subcmd) == ("event", "set_member_complete"):
                return (
                    "BLOCKED: 'sahjhan event set_member_complete' is not "
                    "permitted. A lens is completed by meeting its gates, and "
                    "the engine records it when they pass. Run:\n"
                    "sahjhan --config-dir \"$CLAUDE_PLUGIN_ROOT/enforcement\" "
                    "set complete perspective <lens>"
                )
            return (
                f"BLOCKED: 'sahjhan {subcmd} {sub_subcmd}' is not permitted. "
                f"'{subcmd}' is allowed but '{sub_subcmd}' is blocked."
            )

        if audited:
            foreign = foreign_root or _foreign_config(seg, cwd, moved)
            if foreign:
                return (
                    f"BLOCKED: this sahjhan call would run on {foreign}, not on "
                    "the config this audit runs on. Name the audit's own:\n"
                    f"sahjhan {_OWN_CONFIG_FLAG} {subcmd} …"
                )

    return None


def _unquote(s: str) -> str:
    """Strip surrounding single or double quotes from a shell token."""
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        return s[1:-1]
    # Handle leading quote without closing (e.g., split mid-token)
    return s.lstrip("'\"").rstrip("'\"")


def _segment_references_protected(segment: str, protected: list[str]) -> str | None:
    """Check if any argument in a shell segment references a protected path."""
    args = segment.split()
    for arg in args:
        bare = _unquote(arg)
        for p in protected:
            if bare == p or bare.startswith(p) or ("/" + p) in bare:
                return p
    return None


def _strip_cmd_escapes(seg: str) -> str:
    """Normalize the command name at the start of a segment.

    Shell forms like ``\\cp``, ``"cp"``, and ``'cp'`` invoke the literal
    command (escaping skips alias/function lookup). This strips a single
    leading backslash and any matched quotes around the first whitespace
    token so downstream startswith / basename checks see the canonical
    name.
    """
    seg = seg.lstrip()
    if not seg:
        return seg
    if seg[0] == "\\":
        seg = seg[1:]
    if seg[:1] in ('"', "'"):
        quote = seg[0]
        end = seg.find(quote, 1)
        # Only strip if the quotes wrap the entire first token
        # (i.e., the closing quote is followed by whitespace or EOL).
        if end > 0 and (end == len(seg) - 1 or seg[end + 1].isspace()):
            seg = seg[1:end] + seg[end + 1:]
    return seg


def _cwd_is_inside_plugin(cwd: str) -> bool:
    """Return True if cwd is inside the plugin root.

    PROTECTED paths (enforcement/, hooks/hooks.json, bin/sahjhan, …) are
    plugin-relative. When an installed plugin runs against a target project,
    cwd is the target, so those names collide with unrelated directories in
    the user's own tree (many frameworks have an ``enforcement/`` or
    ``hooks/`` folder). Gate the PROTECTED substring checks on cwd actually
    being inside the plugin — the only place those paths matter.
    """
    try:
        cwd_real = os.path.realpath(cwd)
        plugin_real = os.path.realpath(_PLUGIN_ROOT)
    except (OSError, ValueError):
        return False
    return cwd_real == plugin_real or cwd_real.startswith(plugin_real + os.sep)


def _audit_terminated(cwd: str) -> bool:
    """Return True when the audit in ``cwd`` is terminated (daemon dead).

    The guard on MANAGED paths exists to stop Holtz from nuking the ledger
    mid-run. Once the daemon has died there is no run left to protect, and
    keeping the guard active would trap a user who wants the state removed.

    An unimportable ``_common`` answers "not terminated", which keeps the
    MANAGED guard **on** — the opposite direction from `_daemon_stop_permitted`
    and the protective one in both cases. This reads the same marker
    ``_common._write_terminated_marker`` writes, so it must resolve it the same
    way or a marker written at the anchor is invisible to the guard it releases.
    """
    data_dir = _audit_data_dir(cwd)
    if data_dir is None:
        return False
    return os.path.isfile(os.path.join(data_dir, "terminated"))


# ``{a,b}`` with no brace inside it. Bash writes the word out once for each.
_BRACES_RE = re.compile(r"\{([^{}]*,[^{}]*)\}")
_MAX_BRACE_STEPS = 256


def _expand_braces(word: str) -> list[str]:
    """The words bash makes of ``word``'s comma braces, in bash's order.

    ``f.md{,.bak}`` is ``f.md f.md.bak``, a source and a destination in one
    word. After ``_MAX_BRACE_STEPS`` the braces left in a word are read as one
    ``*``, so a line built to expand without end cannot hold the hook.
    """
    done: list[str] = []
    pending = [word]
    steps = 0
    while pending:
        current = pending.pop()
        group = _BRACES_RE.search(current)
        if group is None:
            done.append(current)
        elif steps >= _MAX_BRACE_STEPS:
            done.append(re.sub(r"\{.*\}", "*", current, flags=re.DOTALL))
        else:
            steps += 1
            before, after = current[:group.start()], current[group.end():]
            pending += [before + part + after for part in reversed(group[1].split(","))]
    return done


def _invocation(tokens: list[str]) -> list[str]:
    """The words of the command ``tokens`` run, its braces expanded, without
    its redirections or the assignments and runners written before it."""
    words = [part for word in _arguments(tokens) for part in _expand_braces(word)]
    while words:
        if words[0] == "!" or re.match(r"\w+=", words[0]):
            words = words[1:]
        elif words[0].rsplit("/", 1)[-1] in _RUNNERS:
            words = words[_past_runner(words, 0):]
        else:
            break
    return words


def _sources_and_destination(words: list[str]) -> tuple[list[str], str]:
    """What ``mv``, ``cp`` or ``install`` takes, and where it puts it."""
    sources: list[str] = []
    destination = None
    rest = iter(words[1:])
    for word in rest:
        if not word.startswith("-"):
            sources.append(word)
            continue
        # -t DIR, -tDIR, -vt DIR, --target-directory DIR, --target-directory=DIR
        target = re.fullmatch(r"-[a-zA-Z]*?t(.*)|--t[^=]*(?:=(.*))?", word, re.DOTALL)
        if target:
            destination = target[1] or target[2] or next(rest, "")
        elif word in ("-S", "--suffix"):
            next(rest, None)
    if destination is None:
        destination = sources.pop() if sources else ""
    return sources, destination


def _removed_words(words: list[str]) -> list[str]:
    """The paths a command takes away, as the command writes them.

    ``rm``, ``rmdir`` and ``unlink`` take everything they name; ``mv`` takes
    everything but its destination. ``git rm`` and ``git mv`` do the same to
    the working tree, unless ``git rm --cached`` leaves it alone.
    """
    name = words[0].rsplit("/", 1)[-1] if words else ""
    if name == "git":
        words = words[1:]
        while words and words[0].startswith("-"):
            words = words[2 if words[0] in ("-C", "-c") else 1:]
        name = words[0] if words else ""
        if name not in ("mv", "rm") or "--cached" in words:
            return []
    if name == "mv":
        removed = _sources_and_destination(words)[0]
    elif name in ("rm", "rmdir", "unlink"):
        removed = [word for word in words[1:] if not word.startswith("-")]
    else:
        return []
    if removed[:1] == ["="]:
        # ``mv = memoryview([1] * 100)``: a heredoc's line in another language,
        # where ``*`` is no glob.
        removed = [word for word in removed if word != "*"]
    return removed


# The option of each that names the file it writes, alone or ending a cluster.
_DOWNLOAD_OPTIONS = {
    "curl": re.compile(r"-[a-zA-Z#]*?o(.*)|--output(?:=(.*))?", re.DOTALL),
    "wget": re.compile(r"-[a-zA-Z]*?O(.*)|--output-document(?:=(.*))?", re.DOTALL),
}


def _written_words(tokens: list[str], words: list[str]) -> list[str]:
    """The paths a command writes to, as the command writes them.

    ``tokens`` holds its redirections and ``words`` is its ``_invocation``. A
    copy into a directory writes the file of the same name there, so ``cp
    old/a.md docs`` gives both ``docs`` and ``docs/a.md``.
    """
    written = _redirect_targets(tokens) + _tee_targets(words) + _sed_inplace_targets(words)
    name = words[0].rsplit("/", 1)[-1] if words else ""
    if name in ("cp", "mv", "install"):
        sources, destination = _sources_and_destination(words)
        written.append(destination)
        for source in sources:
            base = source.rstrip("/").rsplit("/", 1)[-1]
            written.append(f"{destination}/{'*' if base == '.' else base}")
    elif name == "dd":
        written += [word[3:] for word in words if word.startswith("of=")]
    elif name in _DOWNLOAD_OPTIONS:
        for i, word in enumerate(words):
            option = _DOWNLOAD_OPTIONS[name].fullmatch(word)
            if option:
                written.append(option[1] or option[2] or "".join(words[i + 1:i + 2]))
    return written


def _resolved(path: str) -> str:
    """``path`` with its links followed, or as written when no file could have
    that name (a NUL, a lone surrogate)."""
    try:
        return os.path.realpath(path)
    except (OSError, ValueError):
        return os.path.normpath(path)


def _reaches(given: list[str], wanted: list[str], is_dir: bool) -> bool:
    """Whether ``given`` is ``wanted``, a directory that holds it, or, when
    ``wanted`` is a directory, something inside it.

    Both are absolute paths split into components. ``given`` may hold globs,
    which are matched against ``wanted`` and never expanded on disk.
    """
    if len(given) > len(wanted) and not is_dir:
        return False
    return all(
        g == w or fnmatch.fnmatchcase(w, g) for g, w in zip(given, wanted, strict=False)
    )


def _after_cd(words: list[str], dirs: list[str]) -> list[str]:
    """``dirs``, where a line may be running, with where ``words`` may move it.

    The places before a ``cd`` stay: the segments do not say which ``cd`` was
    in a subshell, or failed.
    """
    if words[:1] not in (["cd"], ["pushd"]):
        return dirs
    named = [w for w in words[1:] if not w.startswith("-")]
    if not named:
        return dirs
    moved = [_resolved(os.path.join(d, os.path.expanduser(named[0]))) for d in dirs]
    return dirs + [m for m in dict.fromkeys(moved) if m not in dirs and os.path.isdir(m)]


def _audit_roots(cwd: str | None) -> list[str]:
    """The directories a guarded path hangs off: ``cwd``, and the project root,
    which ``cwd`` may be below or be a linked worktree of."""
    if cwd is None:
        return []
    data_dir = _audit_data_dir(cwd)
    if data_dir is None:
        return [cwd]
    return list(dict.fromkeys([cwd, os.path.dirname(os.path.dirname(os.path.dirname(data_dir)))]))


def managed_target(path: str, cwd: str, managed: list[str]) -> str | None:
    """The entry of ``managed`` a file tool would write to at ``path``."""
    given = _resolved(os.path.join(cwd, path)).split(os.sep)
    for p in managed:
        for root in _audit_roots(cwd):
            wanted = _resolved(os.path.join(root, p)).split(os.sep)
            if len(given) >= len(wanted) and _reaches(given, wanted, p.endswith("/")):
                return p
    return None


def _guarded_by(
    words: list[str], dirs: list[str], roots: list[str], guarded: list[str], *, removing: bool,
) -> list[str]:
    """The guarded paths a command takes away (``removing``) or writes to.

    A word is read twice. As text it catches a path behind a variable
    (``$CLAUDE_PROJECT_DIR/docs/holtz/…``). Resolved against each of ``dirs``
    it catches the same file by any other name: a glob, an absolute path, or a
    bare ``PUNCHLIST.md`` after ``cd docs/holtz``.

    Removing a directory removes what it holds, when it is there to be removed:
    a project with no audit keeps the right to ``rm -rf docs/``.
    """
    words = [w for w in words if not removing or w.rstrip("/") not in ("", ".", "..")]
    if not words:
        return []
    texts = [w for w in words if removing or "$" in w or "`" in w]
    given = [
        _resolved(os.path.join(d, os.path.expanduser(w))).split(os.sep)
        for w in words for d in dirs
    ]

    def reached(p: str, place: str) -> bool:
        wanted = place.split(os.sep)
        holders_count = removing and os.path.exists(place)
        return any(
            _reaches(g, wanted, p.endswith("/"))
            for g in given if holders_count or len(g) >= len(wanted)
        )

    return [
        p for p in guarded
        if any(_segment_references_protected(w, [p, p.rstrip("/")]) for w in texts)
        or any(reached(p, place) for place in {_resolved(os.path.join(r, p)) for r in roots})
    ]


def _audit_state_block(
    tokens: list[str], dirs: list[str], roots: list[str], guarded: list[str],
) -> str | None:
    """Refuse a command that takes a guarded path away or writes to one."""
    words = _invocation(tokens)
    taken = _guarded_by(_removed_words(words), dirs, roots, guarded, removing=True)
    if taken:
        reason = f"BLOCKED: Bash command moves or deletes protected path {', '.join(taken)}. "
        if all(p in PROTECTED for p in taken):
            return reason + "This path cannot be removed during an audit session."
        return reason + (
            "Sahjhan tracks its ledgers and the documents it renders, and one that "
            "goes missing is a permanent protocol violation. To archive a run, copy "
            "the rendered documents, move only the files you wrote, and leave "
            "docs/holtz/runs/ and docs/holtz/.sahjhan/ in place."
        )
    written = _guarded_by(_written_words(tokens, words), dirs, roots, guarded, removing=False)
    if written:
        reason = f"BLOCKED: Bash command writes to protected path {', '.join(written)}. "
        if all(p in PROTECTED for p in written):
            return reason + "This path cannot be modified during an audit session."
        return reason + (
            "Only sahjhan writes its ledgers and the documents it renders from "
            "them. Record the event with sahjhan and the document follows."
        )
    return None


_DAEMON_INIT_PID_CP_RE = re.compile(
    r"\A\s*(?:(?:env\s+)?\S+=\S+\s+)*"
    r"(?:\\)?cp\s+(?:-[a-zA-Z]+\s+)*"
    r"(?:\"|\')?docs/holtz/\.sahjhan/daemon\.pid(?:\"|\')?\s+"
    r"(?:\"|\')?docs/holtz/\.sahjhan/daemon-init-pid(?:\"|\')?\s*\Z"
)


def _is_daemon_init_pid_setup(segment: str) -> bool:
    """Recognize the SKILL-prescribed daemon-init-pid setup copy.

    phase-recon.md instructs::

        cp docs/holtz/.sahjhan/daemon.pid docs/holtz/.sahjhan/daemon-init-pid

    This is a one-shot protocol setup step that ``_daemon_lifecycle.py``
    relies on — without the init-pid file, daemon death detection can't
    distinguish "original daemon" from "restarted daemon with a new key."

    The generic MANAGED_DATA guard would block this because the target
    is inside ``docs/holtz/.sahjhan/``, so we exempt exactly this shape
    (and only this shape — any ``cp`` that lands elsewhere in the
    managed dir is still denied).
    """
    return bool(_DAEMON_INIT_PID_CP_RE.match(segment))


def _check_bash_write(
    command: str, cwd: str | None = None, *, on_stdin: bool = False,
) -> str | None:
    """Check if a bash command writes to any protected or managed path.

    ``on_stdin`` marks a program a shell reads on stdin, whose own stdin programs
    are not followed.

    Returns a block reason string if blocked, None if allowed.
    Splits on shell operators (&&, ||, ;, |, &, newline) and checks each
    segment.

    ``cwd`` determines whether plugin-relative PROTECTED paths are enforced:
    only when the agent is operating inside the plugin tree itself. Managed
    paths (MANAGED_DOCS, MANAGED_DATA) are always cwd-relative and always
    enforced — they live inside the target project's docs/holtz/.

    Every check below reads the *resolved* command. This guard used to parse
    the raw string while the sahjhan guard above it parsed
    ``resolve_indirection(...)``, so one module claimed ownership of
    indirection and the other module protecting ``enforcement/`` — the
    directory holding both of them — did not consult it. ``eval "rm -rf
    enforcement/hooks"`` and ``T=docs/holtz/.sahjhan; rm -rf $T`` walked
    past on that difference alone.
    """
    import re

    command = resolve_indirection(command)

    # Default cwd=None preserves legacy test/dev behavior (check all paths).
    # Hook callers pass the real cwd so PROTECTED isn't enforced against
    # a target project that happens to have a same-named directory.
    if cwd is None or _cwd_is_inside_plugin(cwd):
        protected = list(ALL_PROTECTED)
        # Keep plugin integrity guards on enforcement/, hooks/hooks.json,
        # bin/sahjhan regardless of audit state — those protect the hook
        # code itself, not audit state.
        if cwd is not None and _audit_terminated(cwd):
            protected = list(PROTECTED)
    elif cwd is not None and _audit_terminated(cwd):
        # Terminated audit in a target project — the MANAGED guards exist
        # to preserve a live ledger; the ledger is already dead. Recovery
        # requires removing .sahjhan/ (per the primer's own instructions).
        protected = []
    else:
        protected = list(MANAGED_DOCS + MANAGED_DATA)
    # What `_audit_state_block` keeps: the same paths, and the run ledgers
    # whenever the audit's data directory is one of them.
    guarded = protected + (RUN_LEDGERS if MANAGED_DATA[0] in protected else [])
    dirs = [] if cwd is None else [cwd]
    roots = _audit_roots(cwd)

    # Issue #33: Pre-split interpreter check. A line the segmenter cannot
    # finish is split at every operator from where it stopped, quoted or not,
    # so a python3 -c argument holding a semicolon can put the interpreter and
    # the path in different segments. Check the full command first.
    # Env var regex handles quoted values: FOO="bar baz", FOO='x y', FOO=simple
    _ENV_RE = r'''(?:(?:export\s+)?\w+=(?:"[^"]*"|'[^']*'|\S*)\s*)+'''
    cmd_stripped = _strip_cmd_escapes(re.sub(r'^' + _ENV_RE, '', command.lstrip()).strip())
    # Pad with a leading space so flag matches like ``" -c "`` work at the
    # start of a token without needing a separate first-token branch.
    _cmd_padded = " " + cmd_stripped
    for interp, flags in _INTERP_INLINE_FLAGS.items():
        if cmd_stripped.startswith(interp) and any(f in _cmd_padded for f in flags):
            for p in protected:
                if p in command:
                    return (
                        f"BLOCKED: Bash command uses interpreter to write to protected path '{p}'. "
                        "This path cannot be modified during an audit session."
                    )
            break

    if not on_stdin and (reason := _stdin_program_block(command, cwd, protected)):
        return reason

    # Split on shell operators to handle chained commands (BH-004 run 27).
    # ``resolve=False``: the command was resolved once at the top, and every
    # check in this function reads that same string.
    for seg in shell_segments(command, resolve=False):
        # Protocol-setup exemption: the SKILL-prescribed daemon-init-pid
        # copy is a one-shot setup step that must be allowed to land
        # inside the managed data dir. See _is_daemon_init_pid_setup.
        if _is_daemon_init_pid_setup(seg):
            continue

        # Strip leading env var assignments (FOO=bar, FOO="x y", export X=1, etc.)
        # so that startswith-based command detection isn't bypassed.
        # Handles quoted values with spaces: FOO="bar baz", FOO='bar baz'.
        # Also normalize the command name (\\cp, "cp", 'cp' → cp) so escaped
        # or quoted invocations of cp/rm/python/etc. don't slip past detection.
        seg_cmd = _strip_cmd_escapes(re.sub(
            r'^' + _ENV_RE, '', seg,
        ).strip())

        # Wrapper-script bypass defense (closes the FN twin of the
        # interpreter-write check): if seg invokes an interpreter on an
        # out-of-tree script, read the script and block when it references
        # a protected path. See _out_of_tree_script_block for scope.
        script_block = _out_of_tree_script_block(seg_cmd, cwd, protected)
        if script_block:
            return script_block

        tokens = shell_words(seg, redirects=True)
        dirs = _after_cd(_arguments(tokens), dirs)
        state_block = _audit_state_block(tokens, dirs, roots, guarded)
        if state_block:
            return state_block

        for p in protected:
            # Redirect check: find ALL > and >> in the segment, not just first
            # BH-002 (run 27): quoted > before real redirect bypassed old check
            for op in (">>", ">"):  # check >> before > to avoid partial match
                start = 0
                while True:
                    idx = seg.find(op, start)
                    if idx < 0:
                        break
                    # Skip << (heredoc) — >> at idx means idx-1 might be >
                    if op == ">" and idx > 0 and seg[idx - 1] in "<>":
                        start = idx + 1
                        continue
                    after_op = seg[idx + len(op):].strip()
                    # ``>|`` (noclobber override) writes its target as ``>`` does.
                    if op == ">" and after_op.startswith("|"):
                        after_op = after_op[1:].strip()
                    # Take first whitespace-delimited token as the target
                    target = _unquote(after_op.split()[0]) if after_op.split() else ""
                    if target == p or target.startswith(p):
                        return (
                            f"BLOCKED: Bash command redirects to protected path '{p}'. "
                            "This path cannot be modified during an audit session."
                        )
                    # Shell expansion ($VAR, $(cmd), `cmd`) in redirect targets
                    # defeats static path analysis. Block when the full command
                    # also references a protected path (e.g., TARGET=enforcement/...;
                    # echo > $TARGET). This catches variable-assignment-then-redirect
                    # bypasses without blocking unrelated $VAR redirects.
                    if target and ("$" in target or "`" in target) and p in command:
                        return (
                            f"BLOCKED: Bash redirect uses shell expansion near protected path '{p}'. "
                            "Redirect targets must be literal paths during an audit session."
                        )
                    start = idx + len(op)

            # tee check
            if "tee " in seg:
                tee_idx = seg.find("tee ")
                after_tee = seg[tee_idx + 4:].strip()
                if any(_unquote(arg) == p or _unquote(arg).startswith(p) for arg in after_tee.split()):
                    return (
                        f"BLOCKED: Bash command tees to protected path '{p}'. "
                        "This path cannot be modified during an audit session."
                    )

            # cp/mv/install check: protected path as target.
            # Handles both standard form (target is last arg) and -t/--target-directory
            # form where the target comes after the flag. Also handles full-path
            # commands like /bin/cp, /usr/bin/mv by extracting the basename.
            first_token = seg_cmd.split()[0] if seg_cmd.split() else ""
            cmd_basename = first_token.rsplit("/", 1)[-1] if "/" in first_token else first_token
            if any(cmd_basename == c.strip() for c in ("cp", "mv", "install")):
                args = seg_cmd.split()
                # Check -t / --target-directory flag (target is NOT last arg)
                for i, arg in enumerate(args):
                    if arg in ("-t", "--target-directory") and i + 1 < len(args):
                        target = _unquote(args[i + 1])
                        if target == p or target.startswith(p):
                            return (
                                f"BLOCKED: Bash command copies/moves to protected path '{p}'. "
                                "This path cannot be modified during an audit session."
                            )
                    if arg.startswith("--target-directory="):
                        target = _unquote(arg.split("=", 1)[1])
                        if target == p or target.startswith(p):
                            return (
                                f"BLOCKED: Bash command copies/moves to protected path '{p}'. "
                                "This path cannot be modified during an audit session."
                            )
                # Standard form: target is last argument
                if len(args) >= 3:
                    dest = _unquote(args[-1])
                    if dest == p or dest.startswith(p):
                        return (
                            f"BLOCKED: Bash command copies/moves to protected path '{p}'. "
                            "This path cannot be modified during an audit session."
                        )

            # In-place modification tools: sed -i, perl -pi, patch
            for prefix in ("sed ", "perl "):
                if prefix in seg:
                    ref = _segment_references_protected(seg, [p])
                    if ref:
                        return (
                            f"BLOCKED: Bash command modifies protected path '{p}' in-place. "
                            "This path cannot be modified during an audit session."
                        )
            if "patch " in seg:
                ref = _segment_references_protected(seg, [p])
                if ref:
                    return (
                        f"BLOCKED: Bash command patches protected path '{p}'. "
                        "This path cannot be modified during an audit session."
                    )

            # BH-002 (run 27): Interpreter execution — python -c, dd, wget
            # These can write to arbitrary paths without using shell redirects.
            # Use substring match on full segment — paths may be inside quotes.
            # Only the inline-code flags (-c, -e, --eval) produce statically
            # visible executable content; script-path execution is not
            # inspectable here (see _INTERP_INLINE_FLAGS docstring).
            _seg_padded = " " + seg_cmd
            for interp, flags in _INTERP_INLINE_FLAGS.items():
                if seg_cmd.startswith(interp) and any(f in _seg_padded for f in flags) and p in seg:
                    return (
                            f"BLOCKED: Bash command uses interpreter to write to protected path '{p}'. "
                            "This path cannot be modified during an audit session."
                        )
            if seg_cmd.startswith("dd ") and ("of=" + p) in seg_cmd:
                return (
                    f"BLOCKED: Bash command uses dd to write to protected path '{p}'. "
                    "This path cannot be modified during an audit session."
                )
            if seg_cmd.startswith("wget "):
                args = seg_cmd.split()
                for i, arg in enumerate(args):
                    # BH-006 run 28: handle both -O <path> and --output-document=<path>
                    if arg == "-O" and i + 1 < len(args) and _unquote(args[i + 1]).startswith(p):
                        return (
                            f"BLOCKED: Bash command uses wget to write to protected path '{p}'. "
                            "This path cannot be modified during an audit session."
                        )
                    if arg.startswith("--output-document="):
                        target = _unquote(arg.split("=", 1)[1])
                        if target == p or target.startswith(p):
                            return (
                                f"BLOCKED: Bash command uses wget to write to protected path '{p}'. "
                                "This path cannot be modified during an audit session."
                            )
            # BH-007 run 28: curl -o / --output handler
            if seg_cmd.startswith("curl "):
                args = seg_cmd.split()
                for i, arg in enumerate(args):
                    if arg in ("-o", "--output") and i + 1 < len(args) and _unquote(args[i + 1]).startswith(p):
                        return (
                            f"BLOCKED: Bash command uses curl to write to protected path '{p}'. "
                            "This path cannot be modified during an audit session."
                        )
                    if arg.startswith("--output="):
                        target = _unquote(arg.split("=", 1)[1])
                        if target == p or target.startswith(p):
                            return (
                                f"BLOCKED: Bash command uses curl to write to protected path '{p}'. "
                                "This path cannot be modified during an audit session."
                            )

    return None


# ── #71: TDD gate for ordinary-source writes via Bash ──
# The TDD "failing test before you touch source" gate is enforced against the
# Write/Edit tools (pre_tool_hook.py -> hooks.toml). Bash is an unguarded write
# primitive: `cat > src/foo.py`, heredocs, `tee`, `sed -i` all write source with
# no failing test recorded. These functions extract the *literal* write targets
# of a bash command and route in-repo source targets through the same
# `sahjhan hook eval` TDD gate. Quotes and heredocs are read by ``_shell_norm``,
# so inert heredoc/quoted *data* is never misread as a command (the over-block
# class #71 itself documents).

# The redirections that write their target to a file: >, >>, >| and the
# combined-stream &>, &>>, with or without a file descriptor (2>err). A stream
# dup (>&, 2>&1) writes no file.
_WRITE_REDIRECT_RE = re.compile(r"\d*(?:>>|>\||>)|&>>?")


def _redirect_targets(tokens: list[str]) -> list[str]:
    """Literal targets of the file-writing redirections in a command's tokens.

    ``echo a->b.py`` writes ``b.py`` under bash, and is deliberately not read
    as a redirection: a ``>`` written against a ``-`` is taken for an arrow.
    """
    targets: list[str] = []
    for i, tok in enumerate(tokens):
        if not (isinstance(tok, Redirect) and _WRITE_REDIRECT_RE.fullmatch(tok)):
            continue
        if tok.glued_to == "-":
            continue
        if i + 1 < len(tokens) and not isinstance(tokens[i + 1], Redirect):
            targets.append(tokens[i + 1])
    return targets


def _arguments(tokens: list[str]) -> list[str]:
    """A command's words without its redirections, each of which takes the
    word after it (a file, a descriptor, a heredoc delimiter)."""
    args: list[str] = []
    operand = False
    for tok in tokens:
        if operand:
            operand = False
        elif isinstance(tok, Redirect):
            operand = True
        else:
            args.append(tok)
    return args


def _tee_targets(tokens: list[str]) -> list[str]:
    """File targets of a ``tee`` command (tokens are one command segment)."""
    tokens = _arguments(tokens)
    if not tokens or tokens[0].rsplit("/", 1)[-1] != "tee":
        return []
    return [t for t in tokens[1:] if not t.startswith("-")]


def _sed_inplace_targets(tokens: list[str]) -> list[str]:
    """File target of an in-place ``sed -i`` command (last positional arg)."""
    tokens = _arguments(tokens)
    if not tokens or tokens[0].rsplit("/", 1)[-1] != "sed":
        return []
    if not any(t == "-i" or t.startswith("-i") or t == "--in-place"
               or t.startswith("--in-place") for t in tokens[1:]):
        return []
    last = tokens[-1]
    return [] if last.startswith("-") else [last]


def _bash_write_targets(command: str) -> list[str]:
    """Literal file paths a bash command writes new content to, as written."""
    return [
        target for text, _ in shell_steps(resolve_indirection(command))
        for target in _write_targets(shell_words(text, redirects=True))
    ]


def _write_targets(tokens: list[str]) -> list[str]:
    """Literal file paths one command writes new content to.

    Covers the content-authoring primitives an auditor reaches for to write
    source without the file tools: stdout redirection (``> f``, ``>> f``,
    including heredocs ``cat > f <<EOF``), ``tee``, and in-place ``sed -i``.
    cp/mv are intentionally excluded (rename/backup churn is legitimate; the
    protected-path guard in _check_bash_write still covers those).

    The caller resolves same-line variables and ``eval``/``bash -c`` wrappers
    first, as _check_bash_write does, so ``F=src/a.py; echo x > $F`` writes
    ``src/a.py``, and leaves heredoc bodies out: the text between an opener and
    its terminator is data to this shell, and an issue body that quotes ``x >
    y`` is no redirect. Targets that still hold an expansion ($VAR / $(...) /
    backticks) are dropped — they aren't literal source paths and would only
    add false positives.
    """
    targets = _redirect_targets(tokens) + _tee_targets(tokens) + _sed_inplace_targets(tokens)
    return [t for t in targets if t and "$" not in t and "`" not in t]


class _Whereabouts:
    """The directories each command of a line may run in.

    The gate lets a write go when it lands outside the project, so a ``cd``
    moves the line only as far as it is sure to have worked. After ``cd X &&``
    the line is in X. After ``cd X;`` it is in X if X is there or the line has
    just made it, and otherwise may still be where it was. A ``cd`` in a
    subshell, a loop or a pipeline adds a place and takes none away. One whose
    directory cannot be read may have gone back to any place the line has been.
    A line that may be in more than ``_MOST`` is read as if it never moved.
    """

    _MOST = 50

    # Commands that do not fail in a way that would skip the ``cd`` after them.
    _STEADY = frozenset({"cd", "pushd", "mkdir", "rm", "echo", "export", "true", ":"})
    _FUNCTION_RE = re.compile(r"\bfunction\s|\w\s*\(\s*\)")

    def __init__(self, command: str, cwd: str) -> None:
        self.seen = [cwd]  # everywhere the line may have been
        self.here = [cwd]  # where the next command runs if this one works
        self.later = [cwd]  # where the next command runs if it runs regardless
        self.steady = True  # nothing since the last such command may have failed
        self.forked = False  # nor has one been reached only on a failure
        # Where a function's ``cd`` goes, which any later command may call. A
        # line that only looks as if it defines one is read the same way.
        self.functions = bool(self._FUNCTION_RE.search(command))
        self.called: list[str] = []
        self.changes: list[tuple[str, bool]] = []  # directories made or removed

    def enter(self, tokens: list[str], link: str | None) -> list[str]:
        """Where the command ``tokens`` may run. ``link`` is ``shell_steps``'s."""
        if len(self.seen) > self._MOST:
            return self.seen[:1]
        if link == ALWAYS:
            self.here, self.steady, self.forked = self.later, True, False
        elif link == IF_IT_FAILED:
            self.forked = True
        unsure = link is None or self.forked
        if unsure:
            self.here = self._join(self.here, self.later)
            self.steady = False
        places = self.here = self._join(self.here, self.called)

        words = _invocation(tokens)
        name = words[0] if words else ""
        if name in ("cd", "pushd", "popd", "builtin"):
            self._move(words, unsure)
        elif self.steady and name in ("mkdir", "rm"):
            self.changes += [
                (_resolved(os.path.join(d, w)), name == "mkdir")
                for w in words[1:] if not w.startswith("-") for d in places
            ]
        if name not in self._STEADY and (words or any("$(" in t or "`" in t for t in tokens)):
            self.steady = False
        return places

    @staticmethod
    def _join(*places: list[str]) -> list[str]:
        return list(dict.fromkeys(p for group in places for p in group))

    def _move(self, words: list[str], unsure: bool) -> None:
        named = [w for w in words[1:] if not w.startswith("-") or w == "-"]
        target = named[0] if named else "~"
        if words[0] in ("popd", "builtin") or target == "-" or re.search(r"[$`*?\[+]", target):
            moved, sure = self.seen, False
        else:
            moved = [_resolved(os.path.join(d, os.path.expanduser(target))) for d in self.here]
            sure = self.steady and all(self._there(d) for d in moved)
        self.seen = self._join(self.seen, moved)
        if unsure and self.functions:
            self.called = self._join(self.called, moved)
        self.later = moved if sure else self._join(self.later, moved)
        self.here = self._join(self.here, moved) if unsure else moved
        self.steady = sure

    def _there(self, directory: str) -> bool:
        """Whether ``directory`` exists by the time the line reaches it."""
        wanted = directory.split(os.sep)
        for path, made in reversed(self.changes):
            changed = path.split(os.sep)
            if made and _reaches(wanted, changed, is_dir=False):
                return True
            if not made and _reaches(changed, wanted, is_dir=False):
                return False
        return os.path.isdir(directory)


def _source_writes(command: str, cwd: str) -> Iterator[tuple[str, str]]:
    """Each literal write target of a line, with a directory it may be read
    from."""
    command = resolve_indirection(command)
    line = _Whereabouts(command, cwd)
    for text, link in shell_steps(command):
        tokens = shell_words(text, redirects=True)
        places = line.enter(tokens, link)
        for target in _write_targets(tokens):
            for place in places:
                yield target, place


def commit_places(command: str, cwd: str) -> list[str]:
    """The directories a line's ``git commit`` may have run in."""
    from _protocol_cache import is_git_commit

    command = resolve_indirection(command)
    line = _Whereabouts(command, cwd)
    places: list[str] = []
    for text, link in shell_steps(command):
        where = line.enter(shell_words(text, redirects=True), link)
        if is_git_commit(text):
            places += where
    return list(dict.fromkeys(places)) or [cwd]


def _bash_source_write_tdd_block(
    command: str, cwd: str, event: dict[str, Any] | None = None,
) -> str | None:
    """Route bash writes to ordinary in-repo *source* through the TDD gate (#71).

    ``event`` is the hook event, whose actor the gate judges: a failing test
    opens writes for the agent that recorded it and for no other.

    Returns a block reason if a bash command writes source without a preceding
    failing test recorded, else None. Docs and out-of-repo targets are exempt
    (``_common.source_path``, as for Edit and Write), a target after ``cd``
    being read from where the ``cd`` went; test files are exempt via the
    hooks.toml ``tests/**`` filter applied during eval. Protected/managed paths
    are handled earlier by _check_bash_write, so they never reach here.

    Fails closed like the Write/Edit gate: during a fresh audit, an unverifiable
    gate (missing binary/config, eval failure) blocks. Fast path: no source
    write target, or no active audit -> allow with no subprocess.
    """
    writes = list(_source_writes(command, cwd))
    if not writes:
        return None

    # Only gate during a fresh, active audit. _daemon_lifecycle runs earlier in
    # the Bash chain and fails closed on daemon death, so a stale/None cache
    # here means no live audit.
    try:
        from _common import resolve_config_dir, source_path
        from _protocol_cache import event_actor, is_enforcement_fresh, read_cache
        from _resolve import ensure_sahjhan
    except Exception:
        return None

    rel_targets = list(dict.fromkeys(
        rel for target, place in writes if (rel := source_path(target, place, cwd)) is not None
    ))
    if not rel_targets:
        return None
    if not is_enforcement_fresh(read_cache(cwd)):
        return None

    binary = ensure_sahjhan()
    config_dir, config_found = resolve_config_dir(cwd)
    if binary is None or not config_found:
        return (
            "BLOCKED: cannot verify the TDD gate for a bash source write "
            "(enforcement unavailable). During an active audit, source changes "
            "require a recorded failing test. Use Write/Edit, or retry."
        )

    for rel in rel_targets:
        cmd = [binary, "--config-dir", config_dir, "--json",
               "hook", "eval", "--event", "PreToolUse",
               "--agent-id", event_actor(event or {}), "--tool", "Write", "--file", rel]
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=5, cwd=cwd,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return (
                f"BLOCKED: cannot verify the TDD gate for bash write to '{rel}' "
                f"(enforcement eval failed: {type(exc).__name__}). During an active audit, source changes "
                "require a recorded failing test. Use Write/Edit, or retry."
            )
        try:
            data = json.loads(result.stdout) if result.stdout.strip() else None
        except (json.JSONDecodeError, ValueError):
            data = None
        if data is None:
            return (
                f"BLOCKED: cannot verify the TDD gate for bash write to '{rel}' "
                "(enforcement eval returned no decision). During an active audit, "
                "source changes require a recorded failing test. Use Write/Edit, or retry."
            )
        eval_data = data.get("data", data)
        if eval_data.get("decision") == "block":
            reason = next(
                (m["message"] for m in eval_data.get("messages", [])
                 if m.get("action") == "block"),
                "write and run a failing test before editing source files.",
            )
            return (
                f"BLOCKED: bash writes to source file '{rel}' but no failing test "
                f"is recorded. {reason} "
                "(The TDD gate now covers bash source writes too — #71.)"
            )
    return None


def _maybe_bootstrap_binary(command: str) -> None:
    """Trigger the binary bootstrap on a first invocation of `sahjhan …`.

    The rest of the hook chain defers `ensure_sahjhan()` until a Sahjhan
    audit is already active (primer.py, bash_guard.py, post_tool_hook.py),
    which avoids 100 MB downloads in projects that never use Holtz. That
    ordering is right for steady state but wrong for the first run: the
    skill instructs the model to invoke `sahjhan init` before any audit
    dir exists, and without the binary the command dies with
    "command not found".

    Do the bootstrap here — this hook is PreToolUse, so we run before
    Bash executes. Only fires when the user is actually typing a sahjhan
    command, so uninvolved projects still pay zero download cost.
    Failures are swallowed: if the download doesn't work (offline,
    checksum mismatch) the Bash command fails naturally with a clear
    error Claude can surface to the user.
    """
    for seg in shell_segments(command):
        if _extract_sahjhan_subcmd(seg) is None:
            continue
        try:
            from _resolve import ensure_sahjhan  # local import keeps non-sahjhan Bash fast
            ensure_sahjhan()
        except Exception:
            pass
        return


def main() -> None:
    try:
        event = json.loads(sys.stdin.read())
    except (json.JSONDecodeError, OSError):
        event = {}

    tool_input = event.get("tool_input", {})
    path = tool_input.get("file_path", "")
    command = tool_input.get("command", "")
    cwd = event.get("cwd", os.getcwd())
    tool_name = event.get("tool_name", "")

    # Bash tool: check for write operations and privileged daemon commands
    if command and not path:
        _maybe_bootstrap_binary(command)
        # Allowlist check for sahjhan subcommands (defense-in-depth)
        sahjhan_block = _bash_references_blocked_sahjhan(command, cwd)
        if sahjhan_block:
            _block(sahjhan_block)
            return
        result = _check_bash_write(command, cwd)
        if result:
            _block(result)
            return
        # #71: ordinary-source writes via bash go through the same TDD gate as
        # Write/Edit (protected/managed paths already handled above).
        tdd_block = _bash_source_write_tdd_block(command, cwd, event)
        if tdd_block:
            _block(tdd_block)
            return
        _allow()
        return

    # Grep/Glob tools: defense-in-depth write protection
    # (no read guards needed — secrets live in daemon memory, not on disk)
    if tool_name in ("Grep", "Glob") and not path:
        _allow()
        return

    if not path:
        _allow()
        return

    # No symlink is followed for the PROTECTED prefix match. ``bin/sahjhan``
    # is a symlink to the arch-specific binary, so following it only catches
    # the local machine's arch and misses sibling binaries — the literal prefix
    # catches every ``bin/sahjhan-<arch>``. ``managed_target`` follows them.
    resolved_literal = (
        os.path.normpath(os.path.abspath(path))
        if os.path.isabs(path)
        else os.path.normpath(os.path.join(cwd, path))
    )

    # Protected paths are relative to plugin root, not cwd. For each
    # protected prefix, match on strict boundary characters:
    #   - os.sep → directory containment (``enforcement/foo``)
    #   - ``-`` or ``.`` → suffix on the same base name
    #     (``bin/sahjhan-arm64``, ``bin/sahjhan.bak``)
    # A bare startswith would also match ``enforcement_evil``, which the
    # existing ``test_allows_enforcement_prefix_collision`` test forbids.
    for p in PROTECTED:
        full = os.path.normpath(os.path.join(_PLUGIN_ROOT, p))
        if resolved_literal == full:
            _block(
                f"BLOCKED: {path} is protected enforcement infrastructure. "
                "This file cannot be modified during an audit session."
            )
            return
        if resolved_literal.startswith(full):
            boundary = resolved_literal[len(full):len(full) + 1]
            if boundary in (os.sep, "-", "."):
                _block(
                    f"BLOCKED: {path} is protected enforcement infrastructure. "
                    "This file cannot be modified during an audit session."
                )
                return

    # Terminated audit → ledger dead → MANAGED guards guard nothing.
    # Skip them so the recovery path the primer advertises actually works.
    audit_is_terminated = _audit_terminated(cwd)

    # Managed paths belong to the audited project, not to _PLUGIN_ROOT.
    if not audit_is_terminated:
        if managed_target(path, cwd, MANAGED_DOCS):
            _block(
                f"BLOCKED: {path} is a Sahjhan-managed document. "
                "This file is rendered from ledger state and cannot be modified directly."
            )
            return
        if managed_target(path, cwd, MANAGED_DATA + RUN_LEDGERS):
            _block(
                f"BLOCKED: {path} is in Sahjhan's ledgers or data directory. "
                "This path cannot be modified during an audit session."
            )
            return

    _allow()


def _allow() -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "permissionDecisionReason": "",
        },
        "suppressOutput": True,
    }))
    sys.exit(0)


def _block(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        },
    }))
    sys.exit(0)


if __name__ == "__main__":
    main()
