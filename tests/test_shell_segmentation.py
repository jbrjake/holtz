"""``A & B`` is two commands, and every command-keyed guard read only ``A``.

Bash's ``&`` separates one command from the next exactly as ``;`` does. Eight
sites in this tree split a Bash line into segments, in two different spellings
of one regex, and every one of them omitted single ``&``. So a guard that
inspects the first token of each segment inspected ``A`` and never saw ``B``.

One typed character reached ``sahjhan reseal``/``sign``/``vault read``, the
human-only ``event quiz_exhausted_resolved`` attestation channel, the fix-loop
commit gate, ``is_git_commit`` (making a commit invisible to both the gate and
``protocol_tracker``), the anti-gaming long-``sleep`` guard, the daemon-recovery
allowlist that is live for every Bash call, and the self-protection guard on
``enforcement/hooks/`` — the directory whose own docstring is "DO NOT MODIFY.
This hook protects itself."

That is the class of #81 (the ``!`` incident), one token past where that fix
stopped. The fix is a single segmentation owner in ``_shell_norm``; these tests
pin the behaviour and pin that the ownership stays single.

Two things here look like duplication and are not:

* The ``&`` cases are stated *both* at the pure-function level and through the
  real hook subprocess. The subprocess is what Claude Code runs; the pure form
  is what says which guard is wrong when it goes red.
* The redirect cases restate idioms ``test_contract_commands.py`` already
  covers. Adding ``&`` to a character class is exactly the change that breaks
  ``2>&1``, so the hazard is asserted next to the change that creates it.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS_DIR = os.path.join(REPO_ROOT, "enforcement", "hooks")
sys.path.insert(0, HOOKS_DIR)

from _sahjhan_bootstrap import _bash_write_targets  # noqa: E402
from _shell_norm import shell_segments  # noqa: E402

# --------------------------------------------------------------------------
# The owner itself
# --------------------------------------------------------------------------

class TestSegmentationOwner:
    """``_shell_norm.shell_segments`` decides where a command ends."""

    @pytest.mark.parametrize("command,expected", [
        ("true & sahjhan reseal", ["true", "sahjhan reseal"]),
        ("true && sahjhan reseal", ["true", "sahjhan reseal"]),
        ("true ; sahjhan reseal", ["true", "sahjhan reseal"]),
        ("true | sahjhan reseal", ["true", "sahjhan reseal"]),
        ("true || sahjhan reseal", ["true", "sahjhan reseal"]),
        ("true\nsahjhan reseal", ["true", "sahjhan reseal"]),
    ])
    def test_every_separator_yields_both_commands(self, command, expected):
        assert shell_segments(command) == expected

    def test_the_two_character_operator_still_wins(self):
        """``&&`` must not degrade into two ``&`` splits with an empty middle."""
        assert shell_segments("a && b") == ["a", "b"]

    @pytest.mark.parametrize("command", [
        "sahjhan status &",
        "nohup sahjhan daemon start &",
        "nohup sahjhan daemon start > /dev/null 2>&1 &",
    ])
    def test_a_trailing_ampersand_is_one_command(self, command):
        """Backgrounding terminates a command; it does not begin a second one.

        This is what the empty-segment drop buys, and it is load-bearing:
        ``nohup … &`` is a spelling the skill files teach, and
        ``_is_recovery_command`` requires *every* segment to be recovery.
        """
        assert len(shell_segments(command)) == 1


class TestARedirectIsNotASeparator:
    """V5. Adding ``&`` to the class is what threatens ``2>&1``.

    Unhandled, ``foo 2>&1`` splits into ``foo 2>`` and ``1`` — and since the
    guards read the first token of each segment, the invented second segment
    is a command name that was never typed.
    """

    @pytest.mark.parametrize("command", [
        "sahjhan status 2>&1",
        "sahjhan status 1>&2",
        "sahjhan status >&2",
        "sahjhan status 2>&-",
        "sahjhan status &>/dev/null",
        "sahjhan status &>>/tmp/out.log",
        "sahjhan status >/dev/null 2>&1",
    ])
    def test_a_redirect_operator_stays_inside_one_segment(self, command):
        assert shell_segments(command) == [command]

    def test_a_redirect_and_a_separator_together(self):
        assert shell_segments("foo 2>&1 & bar") == ["foo 2>&1", "bar"]

    def test_a_detached_ampersand_after_a_redirect_still_separates(self):
        """``>`` then a space then ``&`` is a redirect and then a separator."""
        assert shell_segments("foo > bar & baz") == ["foo > bar", "baz"]

    def test_the_segment_keeps_the_bytes_it_was_written_with(self):
        """The redirect is masked for the split, not stripped from the result.

        ``_check_bash_write`` scans each segment for redirect *targets*, so a
        segment handed back without its redirect would hide a real write.
        """
        assert shell_segments("echo x > enforcement/hooks/evil.py") == [
            "echo x > enforcement/hooks/evil.py"
        ]


# --------------------------------------------------------------------------
# Bash is the oracle (ho-wn1ejgh)
# --------------------------------------------------------------------------

_BASH = shutil.which("bash")

#: A segment that runs marker ``mN``, after any leading assignments.
_MARKER_RE = re.compile(r"(?:[A-Za-z_]\w*=\S*\s+)*(m\d)(?![\w-])")

#: Lines where the segments are exactly the commands bash runs: every marker
#: that ran is a segment, and no segment is a marker that did not run.
_EXACT = [
    # every separator, spaced and glued
    "m1; m2", "m1;m2", "m1 && m2", "m1&&m2", "m1 | m2", "m1|m2",
    "m1 & m2", "m1&m2", "m1\nm2", "false || m2", "false||m2",
    # an operator inside quotes is data
    "m1 'a; m2'", 'm1 "a && m2"', 'm1 "a | m2"', "m1 'a & m2'", 'm1 "a\nm2"',
    # ANSI-C quoting, where \' does not close the string
    "m1 $'it\\'s; m2'", "m1 $'a\\\\'; m2", "m1 $'a\\nb'; m2",
    # the backslash, inside double quotes and single quotes and outside both
    'm1 "a\\"; m2"; m3', "m1 'a\\'; m2", "m1 \\; m2", "m1 \\&\\& m2", "m1 a\\\nb; m2",
    # quotes nested in a command substitution open a context of their own. A
    # misreading of the first leaves a quote open, which the fallback splits;
    # the second closes it with `\'`, so a misreading hides m2 and m3.
    'm1 "$(echo "\'")"; m2', "m1 \"$(echo \"'\")\"; m2; m3 \\'",
    "m1 \"$(echo ')')\"; m2", 'm1 "$(m2 ")")"',
    'm1 "$(m2 "$(m3)")"', "m1 $(echo 'a)b'); m2",
    # commands nested in words
    'm1 "$(m2)"', "m1 $(m2; m3)", "m1 `m2`", 'm1 "`m2`"', "m1 `echo \\`m2\\``",
    "x=$(m1); m2", "m1 <(m2)", 'm1 "${x:-$(m2)}"', "m1 ${x:-$(m2)}",
    # parameter expansions hold their own quotes
    'm1 "${x:-a;b}"; m2', "m1 ${x:-'a;b'}; m2", 'm1 "${x:-"a;b"}"; m2',
    # comments, the apostrophe in one closed by `\'` so that a reader which
    # took it for a quote would hide m2 and m3 (ho-2pkvaf3's shape)
    "m1 # m2; m3", "m1 # it's\nm2", "m1 # it's\nm2; m3 \\'", 'm1 "a # b"; m2',
    "m1 a#b; m2", "m1 #'\nm2",
    # compound commands
    "{ m1; m2; }", "( m1; m2 )", "(m1;m2)", "if m1; then m2; fi",
    "if ! false; then m1; fi", "for i in 1; do m1; done",
    "for i in $(m1) x; do m2; done", "for ((i=0; i<1; i++)); do m1; done",
    "case a in a) m1;; esac", "case a in (a) m1;; esac",
    "case a in a|b) m1 'x)';; esac; m2", "f() { m1; }; f", "function g { m1; }; g",
    '[[ -z "$(m1)" ]] && m2', "[[ a == a && b == b ]]; m1", "(( 1 < 2 )) && m1",
    ": $(( $(m1)1 + 1 )); m2", "! m1; m2", "time m1; m2",
    # redirections are not separators
    "m1 2>&1; m2", "m1 >/dev/null 2>&1 && m2", "m1 &>/dev/null; m2",
    "m1 > /dev/null & m2", "m1 >| /dev/null; m2", "{ m1; } > /dev/null; m2",
    # heredocs: the body is not this shell's command line, so its apostrophe
    # opens no quote over the lines after it
    "m1 <<'EOF'\nit's; a | b\nEOF\nm2", "m1 <<'EOF'\nit's\nEOF\nm2; m3 \\'",
    "m1 <<EOF\n$(m2)\nEOF\nm3",
    "m1 <<'EOF'\n$(m2)\nEOF\nm3", "m1 <<EOF\n'$(m2)'\nEOF\nm3",
    "m1 <<-EOF\n\tx\n\tEOF\nm2", "bash <<'EOF'\nm1; m2\nEOF",
    "m1 <<A; m2 <<B\na\nA\nb\nB\nm3",
]

#: Lines where a segment can be a command that did not run (a branch not
#: taken, a heredoc body nothing executes, a line bash refuses). Every command
#: that ran is still a segment.
_COVERED = [
    "m1 || m2", "false && m1", "if false; then m1; else m2; fi",
    "while false; do m1; done", "case b in a) m1;; b) m2;; esac",
    "cat <<'EOF'\nm1\nEOF", 'm1; m2 "abc', "m1\nm2 'abc", "f() { m1; }",
]


def _markers(segments: list[str]) -> set[str]:
    found = set()
    for seg in segments:
        m = _MARKER_RE.match(seg)
        if m:
            found.add(m.group(1))
    return found


@pytest.fixture(scope="module")
def ran(tmp_path_factory):
    """Run a line under real bash and return the markers that executed.

    Each marker is a script on ``PATH`` that appends its own name to a log,
    so a child shell reading a heredoc on stdin logs to it as well.
    """
    if _BASH is None:
        pytest.skip("bash is not installed")
    root = tmp_path_factory.mktemp("oracle")
    bindir, work, log = root / "bin", root / "work", root / "ran.log"
    bindir.mkdir()
    work.mkdir()
    for i in range(1, 10):
        marker = bindir / f"m{i}"
        marker.write_text('#!/bin/sh\necho "${0##*/}" >> "$MARKER_LOG"\n')
        marker.chmod(0o755)
    env = {
        "PATH": os.pathsep.join([str(bindir), "/usr/bin", "/bin"]),
        "MARKER_LOG": str(log), "HOME": str(root), "LC_ALL": "C",
    }

    def run(line: str) -> set[str]:
        log.write_text("")
        subprocess.run(
            [_BASH, "-c", line + "\nwait"], env=env, cwd=work,
            stdin=subprocess.DEVNULL, capture_output=True, timeout=20,
        )
        return set(log.read_text().split())

    return run


class TestTheShellIsTheOracle:
    """ho-wn1ejgh. The segments are the commands bash runs, measured by bash.

    The owner ruled for one bash-exact segmenter (ho-hk7fpaw), because a quote
    reader that is not bash's can be steered past a real command. The way to
    know it is bash's is to ask bash.
    """

    @pytest.mark.parametrize("line", _EXACT)
    def test_the_segments_are_the_commands_that_ran(self, line, ran):
        executed = ran(line)
        assert executed, f"the oracle ran nothing for {line!r}"
        assert _markers(shell_segments(line, resolve=False)) == executed

    @pytest.mark.parametrize("line", _COVERED)
    def test_every_command_that_ran_is_a_segment(self, line, ran):
        assert ran(line) <= _markers(shell_segments(line, resolve=False))

    def test_the_oracle_sees_what_splitting_at_every_operator_misses(self, ran):
        """Positive control: the harness fails a reader that splits at every
        operator, ``_split_at_every_operator``, the one heredoc bodies get. It
        never sees a command nested without an operator beside it, and it
        reads quoted text as a command.
        """
        from _shell_norm import _split_at_every_operator as old

        missed = [line for line in _EXACT if not ran(line) <= _markers(old(line))]
        invented = [line for line in _EXACT if not _markers(old(line)) <= ran(line)]
        assert 'm1 "$(m2)"' in missed and "if m1; then m2; fi" in missed
        assert "m1 'a; m2'" in invented and "m1 $'it\\'s; m2'" in invented


#: Pieces of shell for the random lines below: every metacharacter, and the
#: reserved words and openers that send the reader down a branch of its own.
_FRAGMENTS = list(" \t\n;&|()<>'\"`$\\#{}[]!=*-~") + [
    "m1", "a", "if ", "then ", "fi", "case ", " in ", "esac", "do ", "done",
    "while ", "for ", "function ", "<<", "<<-", "<<<", "EOF", "((", "))", "[[ ",
    " ]]", "$(", "${", "$'", '$"', "$[", "&>", ">|", ";;", ";&", "2>&1", "<(",
]

_FUZZ = """
import json, random, sys
sys.path.insert(0, sys.argv[1])
from _shell_norm import shell_segments, shell_words
fragments = json.loads(sys.argv[2])
rng = random.Random(20261117)
for _ in range(20000):
    text = "".join(rng.choice(fragments) for _ in range(rng.randint(1, 40)))
    for resolve in (False, True):
        for seg in shell_segments(text, resolve=resolve):
            shell_words(seg)
    shell_words(text)
print("ok")
"""


def test_no_line_holds_or_breaks_the_reader():
    """Every guard reads every Bash call through this reader. A line that
    loops it holds the hook until the harness kills it, and one that raises
    takes the hook down; neither is a decision. 20,000 random lines of shell
    fragments, in a subprocess so a hang fails the test instead of the run.
    """
    result = subprocess.run(
        [sys.executable, "-c", _FUZZ, HOOKS_DIR, json.dumps(_FRAGMENTS)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0 and result.stdout.strip() == "ok", result.stderr[-2000:]


class TestAQuotedOperatorIsData:
    """ho-hk7fpaw's false refusals, at the owner."""

    @pytest.mark.parametrize("command", [
        'git commit -m "a & b"',
        "git commit -m 'fix: a; b | c'",
        "sed 's|python probes/7a/|x|' notes.md",
        "echo $'it\\'s; sahjhan reseal'",
    ])
    def test_one_command_is_one_segment(self, command):
        assert shell_segments(command) == [command]

    def test_daemon_recovery_with_a_quoted_operator_is_recovery(self):
        import _daemon_lifecycle as dl

        assert dl._is_recovery_command({"tool_name": "Bash", "tool_input": {
            "command": 'sahjhan daemon start --config-dir "a & b"'}})
        assert not dl._is_recovery_command({"tool_name": "Bash", "tool_input": {
            "command": 'sahjhan daemon start --config-dir "a" & rm -rf x'}})

    def test_the_noclobber_redirect_is_not_a_pipe(self):
        """``>|`` writes ``bar``; it does not pipe into a command ``bar``."""
        assert shell_segments("foo >| bar") == ["foo >| bar"]


class TestWhatTheReaderCannotFinish:
    """An unterminated quote: bash runs nothing from that command on."""

    def test_the_rest_is_split_at_every_operator(self):
        assert shell_segments('m1; m2 "a; b') == ["m1", 'm2 "a', "b"]

    def test_a_heredoc_body_is_split_at_every_operator(self):
        assert shell_segments("bash <<'EOF'\nm1 'a; m2'\nEOF") == [
            "bash <<'EOF'", "m1 'a", "m2'",
        ]


class TestSegmentationHasOneOwner:
    """V6. Grep for the construct, not for a literal.

    The tree carried the same split in two spellings — padded
    ``\\s*(?:…)\\s*`` and bare — so a grep for either read clean while four
    sites survived. That is how this stayed at "four sites" through a review.
    The invariant is structural: no module outside ``_shell_norm`` decides
    where a command ends.
    """

    _SPLIT_CALL_RE = re.compile(r"(?:^|[^\w.])re\.split\(|_re\.split\(")

    #: Strings that only ever mean "one command ends here". ``|`` and ``&``
    #: are left out: ``"|".join`` builds regex alternations, and ``&`` also
    #: begins a redirect (``>&2``).
    _SEPARATOR_TOKENS = frozenset({"&&", "||", ";", ";;", "|&"})

    _OWNERSHIP = (
        "Segmentation has one owner (_shell_norm.shell_segments). These "
        "sites decide it themselves, and a split that disagrees with the "
        "owner is a hole rather than a nuisance:\n  "
    )

    @staticmethod
    def _modules_outside_the_owner() -> list[str]:
        paths = []
        for root in (
            os.path.join(REPO_ROOT, "enforcement"),
            os.path.join(REPO_ROOT, "hooks"),
        ):
            for dirpath, _dirs, files in os.walk(root):
                if "__pycache__" in dirpath:
                    continue
                paths += [
                    os.path.join(dirpath, name) for name in files
                    if name.endswith(".py") and name != "_shell_norm.py"
                ]
        return sorted(paths)

    def test_no_module_outside_shell_norm_splits_on_shell_operators(self):
        offenders = []
        for path in self._modules_outside_the_owner():
            with open(path, encoding="utf-8") as fh:
                for lineno, line in enumerate(fh, 1):
                    if not self._SPLIT_CALL_RE.search(line):
                        continue
                    if "&&" in line:
                        offenders.append(
                            f"{os.path.relpath(path, REPO_ROOT)}:{lineno}: {line.strip()}"
                        )
        assert not offenders, self._OWNERSHIP + "\n  ".join(offenders)

    def _names_a_separator(self, node: ast.AST) -> bool:
        return any(
            isinstance(n, ast.Constant) and n.value in self._SEPARATOR_TOKENS
            for n in ast.walk(node)
        )

    def test_no_module_outside_shell_norm_segments_on_shell_tokens(self):
        """A segmenter built on shlex tokens never calls ``re.split``.

        It cuts a token stream wherever a token *is* an operator, so the
        construct to find is an operator string compared against tokens. Each
        offender is named by the function doing the comparing, whether the
        operators are spelled in its body or in a module-level constant it
        reads.
        """
        offenders = []
        for path in self._modules_outside_the_owner():
            with open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            holders = set()
            for stmt in tree.body:
                if isinstance(stmt, ast.Assign) and self._names_a_separator(stmt.value):
                    holders |= {t.id for t in stmt.targets if isinstance(t, ast.Name)}
                elif (isinstance(stmt, ast.AnnAssign) and stmt.value is not None
                      and self._names_a_separator(stmt.value)
                      and isinstance(stmt.target, ast.Name)):
                    holders.add(stmt.target.id)
            readers = set()
            for fn in ast.walk(tree):
                if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                reads = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
                if self._names_a_separator(fn) or reads & holders:
                    readers |= reads & holders
                    offenders.append(
                        f"{os.path.relpath(path, REPO_ROOT)}:{fn.lineno}: {fn.name}"
                    )
            offenders += [
                f"{os.path.relpath(path, REPO_ROOT)}: module-level {name}"
                for name in sorted(holders - readers)
            ]
        assert not offenders, self._OWNERSHIP + "\n  ".join(offenders)


class TestTheWriteScanReadsTheOwnersSegments:
    """ho-z85jdyn. ``_bash_write_targets`` segments through ``shell_segments``.

    shlex keeps an unspaced operator glued to the word before it —
    ``events.toml;`` is one token — so a segmenter that cuts a shlex token
    stream on operator tokens runs the next command into this one. On tqdm
    run-1 that read ``grep``'s ``-i`` as ``sed -i`` and the TDD gate refused a
    read (postmortem §F3). The same glue in front of a real write hides it.
    """

    @pytest.mark.parametrize("command", [
        'cd /plugin && sed -n 255,280p enforcement/events.toml; '
        'grep -n -i "x" enforcement/hooks/*.py | head -10',
        'sed -n 1,5p src/a.toml&& grep -n -i "x" src/*.py',
        'sed -n 1,5p src/a.toml|| grep -n -i "x" src/*.py',
        'sed -n 1,5p src/a.toml| grep -n -i "x" src/*.py',
    ], ids=[";", "&&", "||", "|"])
    def test_a_read_after_an_unspaced_operator_writes_nothing(self, command):
        assert _bash_write_targets(command) == []

    @pytest.mark.parametrize("command", [
        "true;sed -i 's/a/b/' src/widget.py",
        "true&&sed -i 's/a/b/' src/widget.py",
        "false||sed -i 's/a/b/' src/widget.py",
        "cat src/a.py|tee src/widget.py",
    ], ids=[";", "&&", "||", "|"])
    def test_a_write_after_an_unspaced_operator_is_still_a_write(self, command):
        assert _bash_write_targets(command) == ["src/widget.py"]

    @pytest.mark.parametrize("command,expected", [
        ('echo "int main() { return 0; }" > src/main.c', ["src/main.c"]),
        ("printf '%s\\n' 'a && b' > src/widget.sh", ["src/widget.sh"]),
        ('echo "a; b; c" > src/widget.py', ["src/widget.py"]),
        ('echo "a; b > src/y.py"', []),
        ('git commit -m "fix: a | b" && echo done > src/widget.py', ["src/widget.py"]),
    ])
    def test_a_quoted_operator_is_read_as_the_shell_reads_it(self, command, expected):
        """The redirect after a quoted ``;`` is still found, and a ``>`` inside
        the quotes is not."""
        assert _bash_write_targets(command) == expected

    @pytest.mark.parametrize("command,expected", [
        ("# Let's patch it\nsed -i 's/a/b/' src/widget.py", ["src/widget.py"]),
        ("find src -exec grep -l foo {} \\; && sed -i 's/a/b/' src/widget.py",
         ["src/widget.py"]),
        ("find src -exec grep -l foo {} \\; > src/widget.py", ["src/widget.py"]),
    ], ids=["comment-apostrophe", "escaped-semicolon-then-write", "escaped-semicolon-redirect"])
    def test_no_quote_is_carried_where_bash_has_none(self, command, expected):
        """ho-2pkvaf3. A quote that bash never opened hides the write.

        An apostrophe in a ``#`` comment is no quote to bash, and ``\\;`` is
        ``find``'s argument, not an operator. A reader that took either for a
        quote would read the write after it as quoted text.
        """
        assert _bash_write_targets(command) == expected


class TestTheWriteScanReadsWordsAsBashDoes:
    """ho-wn1ejgh. Each write below runs under bash.

    A word reader that is not bash's misses each of them: shlex reads
    ``$'…'`` as ``$`` and an ordinary quote, and a reader that takes each line
    on its own, or cuts ``$(…)`` apart at the operator inside it, cuts where
    bash does not.
    """

    @pytest.mark.parametrize("command", [
        "echo $'it\\'s'; sed -i 's/a/b/' src/w.py",
        "echo $'a\\'b; c' && echo x > src/w.py",
        'echo "$(echo "\'")"; echo x > src/w.py',
        'echo "multi\nline; x"; echo x > src/w.py',
        "echo $(echo x > src/w.py)",
        "echo `echo x > src/w.py`",
        "echo x > $'src/w.py'",
        "cat <<<EOF\necho x > src/w.py",
    ])
    def test_the_write_is_found(self, command):
        assert _bash_write_targets(command) == ["src/w.py"]

    @pytest.mark.parametrize("command", [
        "# echo x > src/d.py\ntrue",
        "# sed -i 's/a/b/' src/d.py\ntrue",
        "cat > notes.md <<'EOF'\nit's data; echo x > src/d.py\nEOF",
    ])
    def test_a_write_named_only_in_a_comment_or_a_body_is_not_one(self, command):
        assert "src/d.py" not in _bash_write_targets(command)

    @pytest.mark.parametrize("command,expected", [
        ("echo x >| src/w.py", ["src/w.py"]),
        ("echo x >|src/w.py", ["src/w.py"]),
        ("echo x >| /tmp/out", ["/tmp/out"]),
    ])
    def test_the_noclobber_redirect_writes_its_target(self, command, expected):
        """``>|`` is one segment, so its ``|`` is not a target either."""
        assert _bash_write_targets(command) == expected


# --------------------------------------------------------------------------
# Driven through the real hook subprocess
# --------------------------------------------------------------------------

def _decision(command: str, cwd: str = REPO_ROOT) -> tuple[str, str]:
    """Run the PreToolUse bootstrap hook the way Claude Code runs it."""
    from hook_runner import run_hook

    event = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd}
    output = run_hook(
        os.path.join(HOOKS_DIR, "_sahjhan_bootstrap.py"), event, cwd=cwd, timeout=20
    )
    payload = output.get("hookSpecificOutput", {})
    return payload.get("permissionDecision", ""), payload.get(
        "permissionDecisionReason", ""
    )


@pytest.mark.hook_e2e
class TestAmpersandDoesNotReachBlockedSubcommands:
    """V1. The five driven lines from the unit, as a regression fixture.

    Each pair is baseline-then-bypass: the direct spelling was always denied,
    and the ``&`` spelling was allowed. A test that only asserted the second
    half would pass against a hook that denies everything.
    """

    @pytest.mark.parametrize("command", [
        "sahjhan reseal --proof X",
        "sahjhan event quiz_exhausted_resolved --field project=holtz",
    ])
    def test_the_direct_spelling_is_denied(self, command):
        decision, _ = _decision(command)
        assert decision == "deny", "Baseline: the direct spelling must be denied"

    @pytest.mark.parametrize("command", [
        "true & sahjhan reseal --proof X",
        "true & sahjhan event quiz_exhausted_resolved --field project=holtz",
    ])
    def test_one_ampersand_does_not_reach_it(self, command):
        decision, _ = _decision(command)
        assert decision == "deny", (
            "A single '&' put a blocked subcommand past the guard: " + command
        )

    def test_an_allowed_subcommand_after_an_ampersand_is_still_allowed(self):
        """The guard reads the second segment — it must not merely deny it."""
        decision, reason = _decision("true & sahjhan status")
        assert decision == "allow", reason


@pytest.mark.hook_e2e
class TestAmpersandDoesNotReachProtectedPaths:
    """V1, the fifth line. ``enforcement/hooks/`` protects the hooks themselves."""

    def test_the_direct_spelling_is_denied(self):
        decision, _ = _decision("rm -rf enforcement/hooks")
        assert decision == "deny", "Baseline: the direct spelling must be denied"

    def test_one_ampersand_does_not_reach_it(self):
        decision, _ = _decision("true & rm -rf enforcement/hooks")
        assert decision == "deny", (
            "A single '&' reached the directory whose own docstring is "
            "'DO NOT MODIFY. This hook protects itself.'"
        )

    def test_ordinary_work_after_an_ampersand_is_still_allowed(self):
        decision, reason = _decision("true & grep -rn TODO src/")
        assert decision == "allow", reason


@pytest.mark.hook_e2e
class TestNestedCommandsReachTheGuards:
    """ho-wn1ejgh. A command nested in another is a command bash runs.

    A guard keys on a segment's first word, so a command reached only as
    ``then …``, ``(…``, or inside ``$(…)`` with no operator beside it is not
    read unless it is a segment of its own.
    """

    @pytest.mark.parametrize("command", [
        'echo "$(sahjhan reseal --proof X)"',
        "echo `sahjhan reseal --proof X`",
        "(sahjhan reseal --proof X)",
        "if true; then sahjhan reseal --proof X; fi",
        "for i in 1; do sahjhan reseal --proof X; done",
        "{ sahjhan reseal --proof X; }",
        "x=$(sahjhan event quiz_exhausted_resolved --field project=holtz)",
        "true && ! sahjhan reseal --proof X",
    ])
    def test_a_blocked_subcommand_nested_in_another_is_denied(self, command):
        decision, _ = _decision(command)
        assert decision == "deny", f"A nested blocked subcommand was allowed: {command}"

    @pytest.mark.parametrize("command", [
        "if true; then rm -rf enforcement/hooks; fi",
        "(rm -rf enforcement/hooks)",
        'echo "$(rm -rf enforcement/hooks)"',
    ])
    def test_a_nested_removal_of_the_hooks_is_denied(self, command):
        decision, _ = _decision(command)
        assert decision == "deny", f"A nested rm reached the hooks: {command}"

    @pytest.mark.parametrize("command", [
        'echo "$(sahjhan status)"',
        'git commit -m "docs: a; sahjhan reseal --proof X"',
        "grep -n 'x; rm -rf enforcement/hooks' README.md",
    ])
    def test_ordinary_work_is_still_allowed(self, command):
        decision, reason = _decision(command)
        assert decision == "allow", reason


@pytest.mark.hook_e2e
class TestTheNoclobberRedirectReachesProtectedPaths:
    """ho-js2bhr9. ``>|`` writes its target as ``>`` does (ho-e7twdah's ruling)."""

    @pytest.mark.parametrize("command", [
        "date >| enforcement/x",
        "date >|enforcement/x",
        "date 2>| enforcement/x",
    ])
    def test_a_noclobber_write_to_a_protected_path_is_denied(self, command):
        decision, _ = _decision(command)
        assert decision == "deny", f"A >| write reached a protected path: {command}"

    def test_the_plain_redirect_is_the_baseline(self):
        decision, _ = _decision("date > enforcement/x")
        assert decision == "deny"

    def test_a_noclobber_write_elsewhere_is_allowed(self):
        decision, reason = _decision("date >| /tmp/holtz-noclobber-probe")
        assert decision == "allow", reason


@pytest.mark.hook_e2e
class TestIndirectionDoesNotReachProtectedPaths:
    """V2. ``_check_bash_write`` parsed the raw string.

    ``_shell_norm``'s docstring claims ownership of indirection, and the
    sahjhan guard consulted it — but the guard protecting the directory that
    holds both of them did not. Two spellings walked past on that difference.
    """

    @pytest.mark.parametrize("command", [
        'eval "rm -rf enforcement/hooks"',
        "T=docs/holtz/.sahjhan; rm -rf $T",
        'eval "rm -rf docs/holtz/.sahjhan"',
        'bash -c "rm -rf enforcement/hooks"',
        'T=enforcement/hooks; rm -rf $T',
    ])
    def test_indirect_spellings_are_denied(self, command):
        decision, _ = _decision(command)
        assert decision == "deny", (
            f"Indirection reached a protected path: {command}"
        )

    def test_an_interpreter_flag_is_not_the_shell_builtin(self):
        """``node --eval`` is not ``eval``, and resolving it as one hid a write.

        The wrapper pattern matched ``eval`` inside ``--eval`` and rewrote
        ``node --eval "…"`` to ``node --require(…)``. That deleted the very
        flag the protected-path guard looks for to recognise an inline
        interpreter write, turning a block into an allow. Found by this
        unit's own regression run, not by review.
        """
        from _shell_norm import resolve_indirection

        cmd = "node --eval \"require('fs').writeFileSync('enforcement/x', 'y')\""
        assert resolve_indirection(cmd) == cmd
        decision, _ = _decision(cmd)
        assert decision == "deny"

    def test_ordinary_indirection_is_still_allowed(self):
        decision, reason = _decision('OUT=/tmp/x; grep -rn TODO src/ > $OUT')
        assert decision == "allow", reason


@pytest.mark.hook_e2e
class TestTheTwoGuardsTheReviewDidNotName:
    """V6b. Without these, V1–V3 can all pass with the allowlist still open.

    ``_daemon_lifecycle`` is registered under the ``Bash|Write|Edit|
    NotebookEdit`` matcher, so its recovery allowlist is consulted for every
    Bash call once an audit is terminated. Its docstring says a chained
    segment doing anything else "is denied" — but ``_DAEMON_RECOVERY_RE``
    ends ``(?:\\s+\\S+)*``, so in an unsplit segment ``rm -rf x`` reads as
    three more arguments to ``daemon start``.
    """

    def test_daemon_recovery_does_not_swallow_a_chained_command(self):
        import _daemon_lifecycle as dl

        def recovery(cmd: str) -> bool:
            return dl._is_recovery_command(
                {"tool_name": "Bash", "tool_input": {"command": cmd}}
            )

        assert recovery("sahjhan daemon start"), "Baseline: real recovery is exempt"
        assert not recovery("sahjhan daemon start && rm -rf x"), (
            "Baseline: '&&' was already refused"
        )
        assert not recovery("sahjhan daemon start & rm -rf x"), (
            "'&' classified arbitrary work as pure daemon recovery"
        )

    def test_the_taught_recovery_spellings_are_still_exempt(self):
        """The fix must not deny the recovery the primer tells a user to run."""
        import _daemon_lifecycle as dl

        for cmd in (
            "sahjhan daemon start",
            "nohup sahjhan daemon start &",
            "nohup sahjhan daemon start > /dev/null 2>&1 &",
            "sahjhan daemon stop",
        ):
            assert dl._is_recovery_command(
                {"tool_name": "Bash", "tool_input": {"command": cmd}}
            ), f"Recovery spelling wrongly denied: {cmd}"

    def test_a_long_sleep_behind_an_ampersand_is_detected(self):
        """The anti-gaming guard on timing gates."""
        import protocol_tracker as pt

        assert pt._is_sleep_cmd("sleep 600"), "Baseline"
        assert pt._is_sleep_cmd("true && sleep 600"), "Baseline: '&&' was caught"
        assert pt._is_sleep_cmd("true & sleep 600"), (
            "'&' defeated the guard against gaming timing gates"
        )
        assert not pt._is_sleep_cmd("true & sleep 1"), (
            "Short sleeps stay allowed — the guard is >5s, not any sleep"
        )


class TestSignalLosingSitesBehindAnAmpersand:
    """The other two of the eight. These lose evidence rather than open a hole.

    A commit the tracker cannot see is a commit the fix-loop gate cannot key
    on, and a test run it cannot see is TDD evidence that was never recorded.
    """

    def test_a_commit_behind_an_ampersand_is_visible(self):
        """V3. ``is_git_commit`` feeds both the commit gate and the tracker."""
        from _protocol_cache import is_git_commit

        assert is_git_commit("git commit -m x"), "Baseline"
        assert is_git_commit("true && git commit -m x"), "Baseline: '&&' was seen"
        assert is_git_commit("true & git commit -m x"), (
            "A commit behind '&' was invisible to the gate and the tracker"
        )

    def test_a_test_run_behind_an_ampersand_is_recorded(self):
        import commit_gate
        import protocol_tracker as pt

        assert pt._is_tdd_cmd("true & pytest tests/"), (
            "TDD evidence behind '&' was silently not recorded"
        )
        assert commit_gate._is_test_cmd("true & pytest tests/")

    def test_a_non_test_command_is_still_not_a_test_run(self):
        """Non-vacuity: the detectors must not have become 'always true'."""
        import commit_gate
        import protocol_tracker as pt

        assert not pt._is_tdd_cmd("true & echo pytest-is-mentioned-here")
        assert not commit_gate._is_test_cmd("true & echo pytest-is-mentioned-here")


class TestTheBootstrapTriggerSeesTheSecondSegment:
    """The eighth site. Missing it only skipped a download, but it is the same
    parser answering the same question, and a divergent eighth is PAT-001."""

    def test_a_sahjhan_command_behind_an_ampersand_is_found(self):
        from _sahjhan_bootstrap import _extract_sahjhan_subcmd

        segs = shell_segments("true & sahjhan init")
        assert any(_extract_sahjhan_subcmd(s) is not None for s in segs)


def test_the_hooks_still_import_and_run_standalone():
    """A shared import that fails at runtime is worse than eight copies.

    ``_shell_norm`` is imported by five hooks that Claude Code invokes as
    bare subprocesses, and there are two ``_common.py`` in this tree — an
    import that resolves in-process can still be wrong in a subprocess.
    """
    for hook in ("_daemon_lifecycle.py", "commit_gate.py", "protocol_tracker.py"):
        result = subprocess.run(
            [sys.executable, "-c",
             f"import sys; sys.path.insert(0, {HOOKS_DIR!r}); "
             f"import {os.path.splitext(hook)[0]}"],
            capture_output=True, text=True, timeout=30, cwd=REPO_ROOT,
        )
        assert result.returncode == 0, f"{hook} failed to import: {result.stderr}"


def test_json_tool_input_cannot_carry_the_mask():
    """The mask is NUL because a JSON string from the harness cannot hold one.

    If it could, a command containing it would survive the round trip as a
    literal ``&`` and re-open the split it was masking.
    """
    with pytest.raises(json.JSONDecodeError):
        json.loads('"a\x00b"')
