#!/usr/bin/env python3
"""Rewrite indirect command spellings into the direct ones they run.

The enforcement hooks decide what a Bash line does by looking at its tokens.
That works until the line puts the executable behind a variable or a shell
wrapper, at which point the token the hooks look for is not on the line:

    SAH="$CLAUDE_PLUGIN_ROOT/bin/sahjhan"; "$SAH" event quiz_exhausted_resolved
    eval "$CLAUDE_PLUGIN_ROOT/bin/sahjhan daemon stop"
    bash -c "sahjhan status"

Every one of those runs sahjhan. Left unresolved, the stall counter reads a
re-sync as another silent command, and — the reason this module exists — the
blocked-subcommand guard reads a denied invocation as an unrelated one, so
the human-only attestation channel has a second door.

Deliberately narrow. Only variables **assigned on the same line** are
substituted: this resolves the shape an agent actually writes when it is
unsure the binary is on PATH, without pretending to know the surrounding
shell's environment. A variable from elsewhere stays unexpanded, and a
command the hooks already parse is returned byte-identical.

Owned in one place on purpose. Two hooks answering "is this sahjhan?" from
two parsers is PAT-001 (dual-parser-divergence), and this is precisely the
question where a disagreement between them is a hole rather than a nuisance.

The same ownership covers *segmentation* — deciding where one command ends
and the next begins. Eight sites used to answer that themselves, in two
different spellings of one regex, and every one of them omitted a single
``&``. ``A & B`` is two commands, so a guard reading the first token of the
whole line inspected ``A`` and let ``B`` through unread.
"""
from __future__ import annotations

import contextlib
import re

# ``VAR=value`` / ``export VAR=value`` at the start of a line or a segment.
_ASSIGN_RE = re.compile(
    r"""(?:^|(?<=[;&|\n(`])|(?<=\s))(?:export\s+)?([A-Za-z_]\w*)="""
    r"""("(?:[^"]*)"|'(?:[^']*)'|[^\s;&|]*)""",
)

# ``eval "…"`` / ``eval '…'`` / ``bash -c "…"``. The payload is the command
# that actually runs, so the wrapper is replaced by its own argument.
#
# The lookbehind rejects a preceding ``-``, so an interpreter *flag* that
# ends in the same letters is not read as the shell builtin. ``\b`` matched
# inside ``node --eval "…"``, which rewrote it to ``node --require(…)`` —
# the flag eaten, the payload unquoted. That is not academic: the
# protected-path guard identifies an inline interpreter write by finding
# ``--eval`` on the line, so the rewrite turned a block into an allow.
# A word character is rejected for the same reason ``\b`` did.
_WRAPPER_RE = re.compile(
    r"""(?<![-\w])(?:eval|(?:ba|z|k|d?a)?sh\s+-c)\s+("(?:[^"]*)"|'(?:[^']*)')""",
)

_VAR_RE = re.compile(r"\$\{(\w+)\}|\$(\w+)")

# What the text before a word ends with when that word starts a command.
_ENDS_A_COMMAND = (";", "&", "|", "\n", "(")

# Two passes resolve a variable defined in terms of another variable
# (``ROOT=…; SAH=$ROOT/bin/sahjhan``). More passes buy nothing and a cycle
# must not spin, so the count is fixed rather than run to a fixpoint.
_MAX_PASSES = 3


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        return value[1:-1]
    return value


def _collect_assignments(cmd: str) -> dict[str, str]:
    """``VAR=value`` pairs assigned on this line.

    A ``k=v`` whose preceding token is an option — ``--field k=v`` — is that
    option's operand, handed to the program as data, and assigns nothing. An
    option that ended the command before, as in ``head -5; T=x``, has none here.
    Collecting it made ``$k`` elsewhere on the line resolve to ``v``, so the
    guards reasoned about a command string nobody typed.
    """
    found = {}
    for m in _ASSIGN_RE.finditer(cmd):
        before = cmd[: m.start()].rstrip(" \t")
        previous = (before.split() or [""])[-1]
        if previous.startswith("-") and not before.endswith(_ENDS_A_COMMAND):
            continue
        found[m.group(1)] = _unquote(m.group(2))
    return found


def _substitute(cmd: str, values: dict[str, str]) -> str:
    """Replace ``$VAR`` / ``${VAR}`` where VAR was assigned on this line."""
    def repl(match: re.Match[str]) -> str:
        name = match.group(1) or match.group(2)
        return values.get(name, match.group(0))
    return _VAR_RE.sub(repl, cmd)


def _unwrap(cmd: str) -> str:
    """Replace ``eval "X"`` / ``sh -c "X"`` with ``X``."""
    return _WRAPPER_RE.sub(lambda m: _unquote(m.group(1)), cmd)


def resolve_indirection(cmd: str) -> str:
    """Return ``cmd`` with same-line variables and shell wrappers resolved.

    Returns the input unchanged when there is nothing to resolve, so callers
    can apply it unconditionally.
    """
    if "$" not in cmd and "eval" not in cmd and "-c" not in cmd:
        return cmd
    resolved = cmd
    for _ in range(_MAX_PASSES):
        assignments = _collect_assignments(resolved)
        nxt = _unwrap(_substitute(resolved, assignments) if assignments else resolved)
        if nxt == resolved:
            break
        resolved = nxt
    return resolved


# ── Splitting at every operator ──
#
# The reader for text the shell grammar below does not reach: a heredoc body,
# which is data to this shell and a script to a shell that reads it on stdin
# (``bash <<'EOF'``), and the rest of a line the grammar could not finish. It
# cuts at every operator, quoted or not, so it reads more commands than the
# shell runs and never fewer.
#
# ``&&`` and ``||`` are listed before the single-character class so the
# two-character operators still win the alternation.
_SEGMENT_RE = re.compile(r"\s*(?:&&|\|\||[;&|\n])\s*")

# The ``&`` characters that belong to a *redirection* rather than separating
# two commands: fd duplication and closing (``2>&1``, ``>&2``, ``2>&-``) on
# one side, bash's combined-stream redirect (``&>file``, ``&>>file``) on the
# other. Both are one token to the shell, and both appear in commands the
# skill files teach, so splitting inside them would turn ``sahjhan status
# 2>&1`` into ``sahjhan status 2>`` and ``1``.
#
# They are *masked* rather than stripped: a caller that scans a segment for
# redirect targets (``_check_bash_write``) must still see the bytes that were
# written. The mask is NUL, which cannot occur in a JSON tool-input string.
_REDIRECT_AMP_RE = re.compile(r"\d*>>?&|&>>?")
_AMP_MASK = "\x00"


def _mask_redirect_amps(cmd: str) -> str:
    return _REDIRECT_AMP_RE.sub(lambda m: m.group(0).replace("&", _AMP_MASK), cmd)


def _split_at_every_operator(text: str) -> list[str]:
    parts = _SEGMENT_RE.split(_mask_redirect_amps(text))
    return [s for s in (p.replace(_AMP_MASK, "&").strip() for p in parts) if s]


# ── Reading a line as bash does ──

class _Unfinished(Exception):
    """The text ends inside a quote, a substitution or a compound command."""


# How a line reaches a command its own shell runs: see ``shell_steps``.
ALWAYS = "always"
IF_IT_WORKED = "if it worked"
IF_IT_FAILED = "if it failed"

# Characters that end an unquoted word.
_META = frozenset(" \t\n|&;()<>")
_BLANKS = frozenset(" \t")
# A run of characters with no meaning to the word scanner.
_PLAIN_RE = re.compile(r"[^ \t\n|&;()<>\\'\"$`]+")
# A word that is reserved when it stands in command position.
_RESERVED_PEEK = re.compile(r"(\[\[|[!{}]|[a-z]+)(?=[ \t\n;&|()<>]|\Z)")
# Reserved words that open or continue a compound command; the command after
# them is read as one of its own.
_PREFIX_WORDS = frozenset({"!", "{", "if", "then", "elif", "else", "while", "until", "do",
                           "time", "coproc"})
# Reserved words that close one. Redirections written after them belong to
# the compound command.
_CLOSE_WORDS = frozenset({"}", "fi", "done", "esac"})
# Words that begin anything but a simple command.
_NOT_SIMPLE = _PREFIX_WORDS | _CLOSE_WORDS | {"case", "for", "select", "function", "[["}
_COND_END = re.compile(r"\]\](?=[ \t\n;&|()<>]|\Z)")
_TIME_P = re.compile(r"-p(?=[ \t\n]|\Z)")
# A redirection operator, with the file descriptor or ``{var}`` before it.
_REDIRECT_RE = re.compile(
    r"(?:\d+|\{[A-Za-z_][A-Za-z0-9_]*\})?(<<<|<<-|<<|<>|<&|<|>>|>&|>\||>)"
)
_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_FUNCTION_PARENS = re.compile(r"\([ \t]*\)")
# ``name=`` / ``name[i]=`` / ``name+=`` before a compound array value ``(…)``.
_ARRAY_ASSIGN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\[[^\]]*\])?\+?=\(")
_HEREDOC_SPECIAL = re.compile(r"[\\$`]")


class _Reader:
    """Find the commands in a string the way bash's parser finds them.

    Each command's text is recorded as the slice of the input it was written
    in, so a guard reads the bytes that were typed. Commands nested in
    another command's words, ``$(…)``, ``<(…)`` and backticks, are recorded
    after the command that holds them. ``out`` holds ``(text, from_body)``
    pairs, ``from_body`` marking a heredoc body's lines.
    """

    def __init__(self, s: str, out: list[tuple[str | None, bool]]) -> None:
        self.s = s
        self.n = len(s)
        self.out = out
        self.heredocs: list[tuple[str, bool, bool]] = []
        # Every heredoc body read so far, whole. A reader inside backticks adds
        # to it; one inside a body does not, since that body holds its text.
        self.bodies: list[str] = []
        # Where the top-level command being read began, for the fallback.
        self.top_start = 0
        self.top_mark = 0
        # How the line reaches each command its own shell runs, by the place
        # the command has in ``out``. See ``shell_steps``.
        self.links: dict[int, str] = {}

    # ── lists and commands ──

    def read_top(self) -> None:
        self.read_list(0, None, top=True)
        self._heredoc_bodies(self.n)

    def read_list(self, pos: int, closer: str | None, *, top: bool = False,
                  case_body: bool = False) -> int:
        s, n = self.s, self.n
        link = ";"
        while True:
            pos = self._skip_blanks(pos)
            if pos >= n:
                if closer:
                    raise _Unfinished
                return pos
            c = s[pos]
            if c == "\n":
                pos = self._newline(pos)
                if link not in ("&&", "||", "|", "|&"):
                    link = ";"
                continue
            if c == "#":
                pos = self._skip_comment(pos)
                continue
            if closer and c == closer:
                return pos + 1
            if case_body and (s.startswith(";;", pos) or s.startswith(";&", pos)):
                return pos
            if c in ";&|" and not s.startswith("&>", pos):
                length = self._operator_length(pos)
                link = s[pos:pos + length]
                pos += length
                continue
            if c == ")":
                pos += 1
                continue
            if case_body and self._peek_word(pos) == "esac":
                return pos
            if top:
                self.top_start = pos
                self.top_mark = len(self.out)
            # A command that reads nothing still moves the list on, so no
            # input can hold a hook here.
            end = self._command(pos, case_body)
            if top and self._own_shell(pos, end, link):
                self.links[self.top_mark] = {"&&": IF_IT_WORKED, "||": IF_IT_FAILED}.get(link, ALWAYS)
            link = ""
            pos = end if end > pos else pos + 1

    def _own_shell(self, pos: int, end: int, link: str) -> bool:
        """Whether the command at ``pos`` is a simple one the line's own shell
        runs: not grouped, not in a pipeline and not in the background."""
        s = self.s
        if s[pos] == "(" or self._peek_word(pos) in _NOT_SIMPLE or link in ("|", "|&"):
            return False
        after = self._skip_blanks(end)
        operator = s[after:after + self._operator_length(after)]
        return operator not in ("|", "|&", "&")

    def _operator_length(self, pos: int) -> int:
        for op in (";;&", "&&", "||", "|&", ";;", ";&"):
            if self.s.startswith(op, pos):
                return len(op)
        return 1

    def _command(self, pos: int, case_body: bool) -> int:
        s, n = self.s, self.n
        while True:
            pos = self._skip_blanks(pos)
            if pos >= n or s[pos] in "\n;|)#" or (s[pos] == "&" and not s.startswith("&>", pos)):
                return pos
            if s[pos] == "(":
                if s.startswith("((", pos):
                    mark = len(self.out)
                    end = self._arith(pos + 2)
                    if end is not None:
                        return self._trailing_redirects(end, end - 2)
                    del self.out[mark:]
                end = self.read_list(pos + 1, ")")
                return self._trailing_redirects(end, end - 1)
            word = self._peek_word(pos)
            if word in _PREFIX_WORDS:
                pos += len(word)
                if word == "time":
                    m = _TIME_P.match(s, self._skip_blanks(pos))
                    if m:
                        pos = m.end()
                continue
            if word in _CLOSE_WORDS:
                if word == "esac" and case_body:
                    return pos
                return self._trailing_redirects(pos + len(word), pos)
            if word == "case":
                return self._case(pos + 4)
            if word in ("for", "select"):
                return self._for(pos + len(word))
            if word == "function":
                return self._function(pos + 8)
            if word == "[[":
                return self._cond(pos)
            return self._simple(pos)

    def _simple(self, pos: int) -> int:
        """A simple command: words and redirections up to an operator."""
        s, n = self.s, self.n
        slot = len(self.out)
        self.out.append((None, False))
        start: int | None = None
        end = pos
        first_word: str | None = None
        while True:
            pos = self._skip_blanks(pos)
            if pos >= n:
                break
            c = s[pos]
            if c in "\n;|)" or (c == "&" and not s.startswith("&>", pos)):
                break
            if c == "#" and self._starts_comment(pos):
                break
            if start is None:
                start = pos
            if c in "<>" and s.startswith("(", pos + 1):
                end = pos = self.read_list(pos + 2, ")")
                continue
            if c == "(":
                m = _FUNCTION_PARENS.match(s, pos)
                if first_word is not None and _NAME_RE.match(first_word) and m \
                        and s[start:pos].strip() == first_word:
                    # ``name () { …; }`` defines a function. The body is the
                    # compound command that follows, read as the next command.
                    return m.end()
                end = pos = self.read_list(pos + 1, ")")
                continue
            redirect_end = self._redirect_end(pos)
            if redirect_end is not None:
                end = pos = redirect_end
                continue
            m = _ARRAY_ASSIGN_RE.match(s, pos)
            if m:
                end = pos = self._array(m.end())
                continue
            word_end = self._word_end(pos)
            if word_end == pos:
                # A metacharacter no rule above takes, such as a lone ``<``
                # after a word bash would refuse. Step over it.
                word_end = pos + 1
            if first_word is None:
                first_word = s[pos:word_end]
            end = pos = word_end
        if start is not None:
            self.out[slot] = (s[start:end].strip() or None, False)
        return pos

    def _trailing_redirects(self, pos: int, start: int) -> int:
        """Redirections after a compound command, recorded with its closer.

        ``{ a; b; } > out`` writes ``out``: the text ``} > out`` keeps the
        write where a guard reading segments for redirect targets finds it.
        """
        slot = len(self.out)
        self.out.append((None, False))
        end = None
        while True:
            redirect_end = self._redirect_end(self._skip_blanks(pos))
            if redirect_end is None:
                break
            end = pos = redirect_end
        if end is not None:
            self.out[slot] = (self.s[start:end].strip() or None, False)
        return pos

    def _redirect_end(self, pos: int) -> int | None:
        """End of the redirection at ``pos`` and its target, or None if there
        is none there. A heredoc's delimiter is noted for the next newline."""
        s = self.s
        if s.startswith("&>", pos):
            op = "&>>" if s.startswith("&>>", pos) else "&>"
            op_end = pos + len(op)
        else:
            if pos >= self.n or not (s[pos] in "<>" or s[pos].isdigit() or s[pos] == "{"):
                return None
            m = _REDIRECT_RE.match(s, pos)
            if not m or (m.group(1) in ("<", ">") and s.startswith("(", m.end())):
                return None
            op, op_end = m.group(1), m.end()
        target = self._skip_blanks(op_end)
        if target + 1 < self.n and s[target] in "<>" and s[target + 1] == "(":
            return self.read_list(target + 2, ")")
        target_end = self._word_end(target)
        if op in ("<<", "<<-"):
            self._register_heredoc(s[target:target_end], op == "<<-")
        return target_end

    def _case(self, pos: int) -> int:
        s, n = self.s, self.n
        pos = self._word_end(self._skip_blanks(pos))
        pos = self._skip_blanks_and_newlines(pos)
        if self._peek_word(pos) != "in":
            return pos
        pos += 2
        while True:
            pos = self._skip_blanks_and_newlines(pos)
            if pos >= n:
                raise _Unfinished
            if s[pos] == "#":
                pos = self._skip_comment(pos)
                continue
            if self._peek_word(pos) == "esac":
                return self._trailing_redirects(pos + 4, pos)
            if s[pos] == "(":
                pos += 1
            while True:
                pos = self._skip_blanks(pos)
                if pos >= n:
                    raise _Unfinished
                if s[pos] == ")":
                    pos += 1
                    break
                if s[pos] in "|\n":
                    pos += 1
                    continue
                word_end = self._word_end(pos)
                pos = word_end if word_end > pos else pos + 1
            pos = self.read_list(pos, None, case_body=True)
            if pos < n and s[pos] == ";":
                pos += self._operator_length(pos)

    def _for(self, pos: int) -> int:
        s, n = self.s, self.n
        pos = self._skip_blanks(pos)
        if s.startswith("((", pos):
            end = self._arith(pos + 2)
            if end is None:
                raise _Unfinished
            return end
        pos = self._word_end(pos)
        pos = self._skip_blanks_and_newlines(pos)
        if self._peek_word(pos) != "in":
            return pos
        pos += 2
        while True:
            pos = self._skip_blanks(pos)
            if pos >= n or s[pos] in "\n;&|)#":
                return pos
            word_end = self._word_end(pos)
            pos = word_end if word_end > pos else pos + 1

    def _function(self, pos: int) -> int:
        pos = self._word_end(self._skip_blanks(pos))
        m = _FUNCTION_PARENS.match(self.s, self._skip_blanks(pos))
        return m.end() if m else pos

    def _cond(self, pos: int) -> int:
        """``[[ … ]]``: one command, whose ``&&``, ``||``, ``<`` and parens are
        its own operators."""
        s, n = self.s, self.n
        slot = len(self.out)
        self.out.append((None, False))
        start = pos
        pos += 2
        while True:
            pos = self._skip_blanks(pos)
            if pos >= n:
                raise _Unfinished
            if s[pos] == "\n":
                pos = self._newline(pos)
                continue
            m = _COND_END.match(s, pos)
            if m:
                pos = m.end()
                break
            if s.startswith("&&", pos) or s.startswith("||", pos):
                pos += 2
                continue
            if s[pos] in ";&":
                break
            if s[pos] in "()<>!|":
                pos += 1
                continue
            pos = self._word_end(pos)
        self.out[slot] = (s[start:pos].rstrip(), False)
        return self._trailing_redirects(pos, pos)

    def _array(self, pos: int) -> int:
        """The words of a compound array value, after its ``(``."""
        s, n = self.s, self.n
        while True:
            pos = self._skip_blanks_and_newlines(pos)
            if pos >= n:
                raise _Unfinished
            if s[pos] == ")":
                return pos + 1
            if s[pos] == "#" and self._starts_comment(pos):
                pos = self._skip_comment(pos)
                continue
            word_end = self._word_end(pos)
            pos = word_end if word_end > pos else pos + 1

    # ── words ──

    def _word_end(self, pos: int) -> int:
        """End of the word at ``pos``, reading every command nested in it."""
        s, n = self.s, self.n
        while pos < n:
            m = _PLAIN_RE.match(s, pos)
            if m:
                pos = m.end()
                if pos >= n:
                    break
            c = s[pos]
            if c in _META:
                break
            if c == "\\":
                pos += 2
            elif c == "'":
                close = s.find("'", pos + 1)
                if close < 0:
                    raise _Unfinished
                pos = close + 1
            elif c == '"':
                pos = self._dquote_end(pos + 1)
            elif c == "$":
                pos = self._dollar(pos, in_dquote=False)
            elif c == "`":
                pos = self._backtick(pos)
        return min(pos, n)

    def _dquote_end(self, pos: int) -> int:
        """End of a double-quoted string whose opening quote ends before ``pos``."""
        s, n = self.s, self.n
        while pos < n:
            c = s[pos]
            if c == "\\":
                pos += 2
            elif c == '"':
                return pos + 1
            elif c == "$":
                pos = self._dollar(pos, in_dquote=True)
            elif c == "`":
                pos = self._backtick(pos)
            else:
                pos += 1
        raise _Unfinished

    def _dollar(self, pos: int, *, in_dquote: bool) -> int:
        s, n = self.s, self.n
        nxt = s[pos + 1] if pos + 1 < n else ""
        if nxt == "'" and not in_dquote:
            # ANSI-C quoting: a backslash escapes the next character,
            # ``\'`` included, which is where shlex and bash part ways.
            j = pos + 2
            while j < n:
                if s[j] == "\\":
                    j += 2
                elif s[j] == "'":
                    return j + 1
                else:
                    j += 1
            raise _Unfinished
        if nxt == '"' and not in_dquote:
            return self._dquote_end(pos + 2)
        if nxt == "(":
            if s.startswith("((", pos + 1):
                mark = len(self.out)
                end = self._arith(pos + 3)
                if end is not None:
                    return end
                del self.out[mark:]
            return self.read_list(pos + 2, ")")
        if nxt == "{":
            return self._brace_end(pos + 2, in_dquote)
        if nxt == "[":
            return self._bracket_end(pos + 2)
        return pos + 1

    def _brace_end(self, pos: int, in_dquote: bool) -> int:
        """End of a ``${…}`` expansion, after its ``${``."""
        s, n = self.s, self.n
        while pos < n:
            c = s[pos]
            if c == "\\":
                pos += 2
            elif c == "}":
                return pos + 1
            elif c == "'" and not in_dquote:
                close = s.find("'", pos + 1)
                if close < 0:
                    raise _Unfinished
                pos = close + 1
            elif c == '"':
                pos = self._dquote_end(pos + 1)
            elif c == "$":
                pos = self._dollar(pos, in_dquote=in_dquote)
            elif c == "`":
                pos = self._backtick(pos)
            else:
                pos += 1
        raise _Unfinished

    def _bracket_end(self, pos: int) -> int:
        """End of a ``$[…]`` arithmetic expansion, after its ``$[``."""
        s, n = self.s, self.n
        depth = 0
        while pos < n:
            c = s[pos]
            if c == "[":
                depth += 1
            elif c == "]":
                if depth == 0:
                    return pos + 1
                depth -= 1
            elif c == "$" or c == "`":
                pos = self._dollar(pos, in_dquote=True) if c == "$" else self._backtick(pos)
                continue
            pos += 1
        raise _Unfinished

    def _arith(self, pos: int) -> int | None:
        """End of ``((…))`` after its ``((``, or None when it is not arithmetic.

        ``$((a); b)`` is a command substitution holding a subshell. Bash
        tells the two apart by whether the parens close as ``))``.
        """
        s, n = self.s, self.n
        depth = 0
        while pos < n:
            c = s[pos]
            if c == "\\":
                pos += 2
                continue
            if c == '"':
                pos = self._dquote_end(pos + 1)
                continue
            if c == "'":
                close = s.find("'", pos + 1)
                if close < 0:
                    return None
                pos = close + 1
                continue
            if c == "$":
                pos = self._dollar(pos, in_dquote=True)
                continue
            if c == "`":
                pos = self._backtick(pos)
                continue
            if c == "(":
                depth += 1
            elif c == ")":
                if depth == 0:
                    return pos + 2 if s.startswith("))", pos) else None
                depth -= 1
            pos += 1
        return None

    def _backtick(self, pos: int) -> int:
        """End of a backtick substitution, reading the commands inside it.

        Inside backticks a backslash before ``$``, a backtick or a backslash
        is removed before the text is read as commands.
        """
        s, n = self.s, self.n
        j = pos + 1
        body: list[str] = []
        while j < n:
            c = s[j]
            if c == "\\" and j + 1 < n:
                if s[j + 1] in "$`\\":
                    body.append(s[j + 1])
                else:
                    body.append(s[j:j + 2])
                j += 2
                continue
            if c == "`":
                inner = _Reader("".join(body), self.out)
                inner.bodies = self.bodies
                inner.read_list(0, None)
                inner._heredoc_bodies(inner.n)
                return j + 1
            body.append(c)
            j += 1
        raise _Unfinished

    # ── blanks, comments, heredocs ──

    def _skip_blanks(self, pos: int) -> int:
        s, n = self.s, self.n
        while pos < n:
            if s[pos] in _BLANKS:
                pos += 1
            elif s[pos] == "\\" and s.startswith("\n", pos + 1):
                pos += 2
            else:
                break
        return pos

    def _skip_blanks_and_newlines(self, pos: int) -> int:
        while True:
            pos = self._skip_blanks(pos)
            if pos < self.n and self.s[pos] == "\n":
                pos = self._newline(pos)
                continue
            return pos

    def _starts_comment(self, pos: int) -> bool:
        return pos == 0 or self.s[pos - 1] in _META

    def _skip_comment(self, pos: int) -> int:
        eol = self.s.find("\n", pos)
        return self.n if eol < 0 else eol

    def _peek_word(self, pos: int) -> str | None:
        m = _RESERVED_PEEK.match(self.s, pos)
        return m.group(1) if m else None

    def _register_heredoc(self, raw: str, strip_tabs: bool) -> None:
        quoted = any(q in raw for q in "'\"\\")
        delim = re.sub(r"""\\(.)|['"]""", lambda m: m.group(1) or "", raw)
        self.heredocs.append((delim, strip_tabs, not quoted))

    def _newline(self, pos: int) -> int:
        """Step over a newline, and over the heredoc bodies it begins."""
        return self._heredoc_bodies(pos + 1)

    def _heredoc_bodies(self, pos: int) -> int:
        s, n = self.s, self.n
        pending, self.heredocs = self.heredocs, []
        for delim, strip_tabs, expands in pending:
            body_start = pos
            body_end = n
            while pos < n:
                eol = s.find("\n", pos)
                line_end = n if eol < 0 else eol
                line = s[pos:line_end]
                if (line.lstrip("\t") if strip_tabs else line) == delim:
                    body_end = pos
                    pos = n if eol < 0 else eol + 1
                    break
                pos = n if eol < 0 else eol + 1
            body = s[body_start:body_end]
            self.bodies.append(body)
            self.out.extend((seg, True) for seg in _split_at_every_operator(body))
            if expands:
                self._heredoc_expansions(body)
        return pos

    def _heredoc_expansions(self, body: str) -> None:
        """The commands an unquoted heredoc's body runs as it is expanded.

        Quotes mean nothing in such a body, so ``'$(cmd)'`` still runs
        ``cmd``; only a backslash protects a ``$`` or a backtick.
        """
        inner = _Reader(body, self.out)
        j = 0
        while True:
            m = _HEREDOC_SPECIAL.search(body, j)
            if not m:
                return
            j = m.start()
            if body[j] == "\\":
                j += 2
            elif body[j] == "`":
                j = inner._backtick(j)
            elif body.startswith(("$(", "${", "$["), j):
                j = inner._dollar(j, in_dquote=True)
            else:
                j += 1


def _read_segments(cmd: str) -> list[tuple[str, bool, str | None]]:
    """``(text, from_body, link)`` for each command in ``cmd``, in order.
    ``link`` is ``shell_steps``'s.

    A line this reader cannot finish is read up to the command where it
    stopped, and from there on split at every operator. Bash runs nothing
    from that point either, so the fallback can only read more.
    """
    out: list[tuple[str | None, bool]] = []
    reader = _Reader(cmd, out)
    try:
        reader.read_top()
    except _Unfinished:
        del out[reader.top_mark:]
        out.extend((seg, False) for seg in _split_at_every_operator(cmd[reader.top_start:]))
    return [(text, from_body, reader.links.get(i))
            for i, (text, from_body) in enumerate(out) if text]


def heredoc_bodies(cmd: str) -> list[str]:
    """Each heredoc body of ``cmd``, whole. The caller resolves indirection."""
    reader = _Reader(cmd, [])
    with contextlib.suppress(_Unfinished):
        reader.read_top()
    return reader.bodies


_ANSI_C_ESCAPES = {
    "a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "n": "\n",
    "r": "\r", "t": "\t", "v": "\v", "\\": "\\", "'": "'", '"': '"', "?": "?",
}
_ANSI_C_RE = re.compile(
    r"\\(?:([abeEfnrtv\\'\"?])|x([0-9A-Fa-f]{1,2})|u([0-9A-Fa-f]{1,4})"
    r"|U([0-9A-Fa-f]{1,8})|([0-7]{1,3})|c(.))",
    re.DOTALL,
)


def _ansi_c(body: str) -> str:
    def repl(m: re.Match[str]) -> str:
        simple, hex2, hex4, hex8, octal, ctrl = m.groups()
        if simple:
            return _ANSI_C_ESCAPES[simple]
        if ctrl:
            return chr(ord(ctrl) & 0x1F)
        if octal:
            return chr(int(octal, 8) & 0xFF)
        code = int(hex2 or hex4 or hex8, 16)
        return chr(code) if code <= 0x10FFFF else m.group(0)
    return _ANSI_C_RE.sub(repl, body)


class Redirect(str):
    """A redirection operator, as ``shell_words(…, redirects=True)`` reads it.

    ``glued_to`` is the character written immediately before the operator, or
    ``""`` when a blank precedes it, so a caller can tell ``a->b`` from
    ``a - > b``.
    """

    glued_to: str

    def __new__(cls, op: str, glued_to: str) -> Redirect:
        self = super().__new__(cls, op)
        self.glued_to = glued_to
        return self


# A redirection operator inside a word, longest spelling first.
_WORD_REDIRECT_RE = re.compile(r"&>>|&>|>>|>\||>&|<<<|<<-|<<|<>|<&|>|<")


class _WordReader(_Reader):
    """Words of one command, quotes removed as bash removes them.

    Only blanks and newlines separate words, as they do for shlex, so a
    redirection written against its target (``>f.py``, ``2>err``) stays one
    word, unless ``redirects`` asks for bash's reading, where each operator is
    a ``Redirect`` of its own. Expansions (``$(…)``, ``${…}``, backticks) are
    kept as written. Text that ends inside a quote keeps the rest of the text
    as that quote's.
    """

    def __init__(self, s: str, *, redirects: bool = False) -> None:
        super().__init__(s, [])
        self.redirects = redirects

    def words(self) -> list[str]:
        s, n = self.s, self.n
        words: list[str] = []
        pos = 0
        while True:
            while pos < n and (s[pos] in " \t\n" or s.startswith("\\\n", pos)):
                pos += 2 if s[pos] == "\\" else 1
            if pos >= n:
                return words
            tokens, pos = self._word_tokens(pos)
            words += tokens

    def _word_tokens(self, pos: int) -> tuple[list[str], int]:
        """The word at ``pos``, or with ``redirects`` the words and operators
        it is made of."""
        s, n = self.s, self.n
        tokens: list[str] = []
        buf: list[str] = []
        quoted = False
        word_start = pos
        while pos < n:
            c = s[pos]
            if c in " \t\n":
                break
            nxt = s[pos + 1] if pos + 1 < n else ""
            m = _WORD_REDIRECT_RE.match(s, pos) if self.redirects and c in "<>&" else None
            if m and c in "<>" and nxt == "(":
                end = self._substitution_end(pos + 2)
                buf.append(s[pos:end])
                pos = end
            elif m:
                op = m.group(0)
                word = "".join(buf)
                if word.isdigit() and not quoted:
                    # ``2>``: a file descriptor written against its operator
                    # is part of the operator.
                    before = s[word_start - 1] if word_start > 0 else ""
                    tokens.append(Redirect(word + op, "" if before in " \t\n" else before))
                else:
                    if buf or quoted:
                        tokens.append(word)
                    before = s[pos - 1] if pos > 0 else ""
                    tokens.append(Redirect(op, "" if before in " \t\n" else before))
                buf, quoted = [], False
                pos = word_start = m.end()
            elif c == "\\":
                if nxt != "\n":
                    buf.append(nxt or "\\")
                quoted = True
                pos += 2
            elif c == "'":
                close = s.find("'", pos + 1)
                close = n if close < 0 else close
                buf.append(s[pos + 1:close])
                quoted = True
                pos = close + 1
            elif c == '"' or (c == "$" and nxt == '"'):
                text, pos = self._dquote_value(pos + (2 if c == "$" else 1))
                buf.append(text)
                quoted = True
            elif c == "$" and nxt == "'":
                end = self._expansion_end(pos, in_dquote=False)
                body = s[pos + 2:end - 1] if s[end - 1] == "'" else s[pos + 2:]
                buf.append(_ansi_c(body))
                quoted = True
                pos = end
            elif c == "`" or (c == "$" and nxt in "({["):
                end = self._expansion_end(pos, in_dquote=False)
                buf.append(s[pos:end])
                pos = end
            else:
                buf.append(c)
                pos += 1
        if buf or quoted:
            tokens.append("".join(buf))
        return tokens, pos

    def _substitution_end(self, pos: int) -> int:
        """End of a process substitution whose ``<(`` or ``>(`` ends before
        ``pos``, or of the text when it does not close."""
        try:
            return self.read_list(pos, ")")
        except _Unfinished:
            return self.n

    def _dquote_value(self, pos: int) -> tuple[str, int]:
        s, n = self.s, self.n
        buf: list[str] = []
        while pos < n:
            c = s[pos]
            nxt = s[pos + 1] if pos + 1 < n else ""
            if c == '"':
                return "".join(buf), pos + 1
            if c == "\\" and nxt in '$`"\\\n':
                if nxt != "\n":
                    buf.append(nxt)
                pos += 2
            elif c == "`" or (c == "$" and nxt in "({["):
                end = self._expansion_end(pos, in_dquote=True)
                buf.append(s[pos:end])
                pos = end
            else:
                buf.append(c)
                pos += 1
        return "".join(buf), n

    def _expansion_end(self, pos: int, *, in_dquote: bool) -> int:
        """End of the backtick or ``$`` form at ``pos``, or of the text when it
        does not close."""
        try:
            if self.s[pos] == "`":
                return self._backtick(pos)
            return self._dollar(pos, in_dquote=in_dquote)
        except _Unfinished:
            return self.n


def shell_words(text: str, *, redirects: bool = False) -> list[str]:
    """The words of one command, quotes removed as bash removes them.

    The quote reader is ``shell_segments``'s, so a segment's words agree with
    its boundaries: ``$'it\\'s'`` is the word ``it's``, which shlex reads as
    an open quote. Only blanks and newlines separate words, so ``>f.py`` and
    ``2>&1`` stay one word each, as shlex leaves them.

    ``redirects=True`` reads redirections as bash does: each operator outside
    quotes is a ``Redirect`` word of its own, with a file descriptor written
    against it (``2>``), so ``x>f.py`` is ``x``, ``>``, ``f.py`` and ``"x>f"``
    is one word.
    """
    return _WordReader(text, redirects=redirects).words()


_SAHJHAN_NAME_RE = re.compile(r"(?:.*/)?sahjhan(?:-[^/]+)?", re.IGNORECASE | re.DOTALL)


def names_sahjhan(word: str) -> bool:
    """Whether a command word, its quotes removed, names the sahjhan binary.

    ``bin/`` holds one ``sahjhan-<triple>`` per platform with ``sahjhan`` linked
    to this machine's, and the primer prints the first name. Case is ignored
    because macOS finds the file under any.
    """
    return _SAHJHAN_NAME_RE.fullmatch(word) is not None


def piped_into(cmd: str, segment: str) -> str | None:
    """The command that reads ``segment``'s output through a pipe, or None.

    ``segment`` is one of ``shell_segments(cmd)``.
    """
    after = resolve_indirection(cmd).partition(segment)[2].lstrip()
    if not after.startswith("|") or after.startswith("||"):
        return None
    return next(iter(shell_words(after.lstrip("|&"))), "")


def shell_segments(cmd: str, *, resolve: bool = True, heredoc_bodies: bool = True) -> list[str]:
    """Split ``cmd`` into the commands the shell would run, in order.

    The one place segmentation is decided. Resolves indirection first, so
    every caller keys on the command that runs rather than the spelling it
    was written in, then reads the line as bash's parser does: ``&&``,
    ``||``, ``;``, ``|``, ``&`` and newline end a command where bash reads
    them as operators, and inside quotes, comments, ``[[ … ]]`` and
    ``(( … ))`` they do not. ``git commit -m "a; b"`` is one segment.

    Every command bash would run is a segment of its own: the ones nested in
    ``$(…)``, backticks, ``<(…)``, subshells, groups and the bodies of
    ``if``, ``while``, ``for``, ``case`` and functions, each after the
    command that holds it. A reserved word is not part of a segment, so
    ``if true; then sahjhan reseal; fi`` yields ``true`` and ``sahjhan
    reseal``. A compound command's redirections are a segment of their own,
    with the word that closed it: ``} > out``.

    A heredoc body's lines are segments too, split at every operator: data to
    this shell, a script to a shell that reads them, and the guards cannot
    tell which. ``heredoc_bodies=False`` leaves them out, for a caller that
    reads only this shell's command lines. An unquoted heredoc's expansions
    are read as commands either way, since the shell runs them while it
    builds the body.
    """
    if resolve:
        cmd = resolve_indirection(cmd)
    return [text for text, from_body, _ in _read_segments(cmd)
            if heredoc_bodies or not from_body]


def shell_steps(cmd: str) -> list[tuple[str, str | None]]:
    """The commands of ``cmd`` outside heredoc bodies, each with how the line
    reaches it. The caller resolves indirection.

    ``ALWAYS`` is a command the line's own shell runs whatever came before it,
    ``IF_IT_WORKED`` and ``IF_IT_FAILED`` one it runs when what came before
    succeeded or failed. ``None`` is a command in a subshell, a pipeline, the background or
    a compound command: it may run elsewhere, more than once or not at all.
    """
    return [(text, link) for text, from_body, link in _read_segments(cmd) if not from_body]
