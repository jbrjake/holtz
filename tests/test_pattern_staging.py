"""A converged run finalizes without asking anyone about its new bug patterns.

`finalize` needs `pattern_contribution_complete`. In tqdm run 2 the only outcomes
were ones a person had to supply, and `gh` does not work in the sandbox the audit
arms, so the run sat converged for eleven hours. New patterns are staged as files
instead, and nothing is submitted until the user asks.
"""
from __future__ import annotations

import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
REFERENCES = REPO_ROOT / "skills" / "holtz" / "references"
sys.path.insert(0, str(REPO_ROOT / "enforcement" / "hooks"))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from seeded_plugin import make_seeded_plugin, seed  # noqa: E402

STAGED_IN = "docs/holtz/pattern-submissions/"
_RUN = ("--field", "project=t", "--field", "run=1", "--field", "auditor=holtz")


def _section(filename: str, heading: str) -> str:
    """The text under one heading, up to the next of the same level or higher."""
    text = (REFERENCES / filename).read_text(encoding="utf-8")
    body = text[text.index(f"\n{heading}") + 1:]
    level = len(heading) - len(heading.lstrip("#"))
    following = re.search(rf"\n#{{1,{level}}} ", body)
    return body[:following.start()] if following else body


@pytest.fixture
def sah(tmp_path):
    from _resolve import ensure_sahjhan  # noqa: PLC0415

    binary = ensure_sahjhan()
    if not binary:
        pytest.skip("sahjhan binary not available")
    config = make_seeded_plugin(tmp_path) / "enforcement"
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "init", "-q", str(project)], check=True, capture_output=True)

    def run(*args):
        return subprocess.run([binary, "--config-dir", str(config), *args],
                              cwd=project, capture_output=True, text=True, timeout=60)

    for args in (("init",), seed("converged"),
                 ("event", "baseline_updated", *_RUN, "--field", "sections_changed=none"),
                 ("event", "living_punchlist_updated", *_RUN,
                  "--field", "patterns_added=1", "--field", "hotspots_updated=0")):
        result = run(*args)
        assert result.returncode == 0, f"{args}\n{result.stdout}\n{result.stderr}"
    return run


@pytest.mark.integration
@pytest.mark.parametrize("outcome", ["staged", "no_new_patterns"])
def test_the_taught_record_lets_a_converged_run_finalize(sah, outcome):
    taught = re.search(r"^sahjhan .* event pattern_contribution_complete .*$",
                       _section("phase-finalize.md", "### Step 18"), re.M)
    assert taught
    offered = re.search(r"outcome=<([^>]+)>", taught.group(0))
    assert offered and set(offered.group(1).split("|")) == {"staged", "no_new_patterns"}
    words = shlex.split(taught.group(0).replace(offered.group(0), f"outcome={outcome}")
                        .replace("run=N", "run=1"))

    assert sah("transition", "finalize").returncode != 0, "nothing was waiting on the record"
    recorded = sah(*words[words.index("event"):])
    assert recorded.returncode == 0, recorded.stderr
    finalized = sah("transition", "finalize")
    assert finalized.returncode == 0, finalized.stdout + finalized.stderr


def test_the_run_stages_and_asks_nothing():
    protocol = (REFERENCES / "pattern-contribution-protocol.md").read_text(encoding="utf-8")
    in_the_run, _, on_request = protocol.partition("\n## 5. Submit")
    assert on_request.splitlines()[0] == ", When the User Asks"
    stage = in_the_run[in_the_run.index("\n## 4. Stage"):]
    assert STAGED_IN in stage and "PR-BODY.md" in stage
    for sends in ("gh pr create", "gh auth", "MCP"):
        assert sends not in in_the_run and sends in on_request
    for text in (in_the_run, _section("phase-finalize.md", "### Step 18"),
                 _section("justine-skill.md", "### J6")):
        assert "?" not in text
        assert "permission" not in text.lower()


def test_the_last_message_names_the_staged_files_before_it_ends():
    last = _section("phase-finalize.md", "### Step 20")
    message = "\n".join(line for line in last.splitlines() if line.startswith(">"))
    assert message.index(STAGED_IN) < message.index("Audit complete")
    assert "`staged`" in last
