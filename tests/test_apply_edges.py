"""`impact_graph.py apply_edges`: a sweep's proposed links reach the graph (ho-wj3a708).

In tqdm run 2 the sweeps proposed some 900 links under a `Proposed Edges` heading and
nothing read them after the second day, while 559 blast-radius queries went to the
graph they were missing from. The command runs as a subprocess, as an agent runs it.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from git_env import scrubbed_env  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "skills" / "holtz" / "scripts" / "impact_graph.py"

APP = """\
LIMIT: int = 3


class Base(
    object,
):
    def run(self):
        return 0


class App(Base):
    def run(self):
        return LIMIT


async def main():
    return App().run()
"""


class Project:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.graph_path = root / "docs" / "holtz" / "impact-graph.json"
        self.write("src/app.py", APP)
        self.write("tests/test_app.py", "def test_run():\n    assert True\n")

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.root,
                              capture_output=True, text=True, env=scrubbed_env())

    def apply(self, *links: str, heading: str = "## Proposed Edges") -> dict:
        report = self.write("docs/holtz/audit/lens-security.md",
                            "\n".join(["# security", "a|b|c is not a link", heading, *links, ""]))
        out = self.run("apply_edges", str(report.relative_to(self.root)))
        assert out.returncode == 0, out.stderr
        return json.loads(out.stdout)

    @property
    def graph(self) -> dict:
        return json.loads(self.graph_path.read_text())

    @property
    def links(self) -> list[tuple[str, str, str]]:
        return [(e["source"], e["target"], e["type"]) for e in self.graph["edges"]]

    def git(self, *args: str, date: str = "2026-12-01T12:00:00") -> None:
        subprocess.run(
            ["git", "-c", "user.email=t@example.com", "-c", "user.name=T", *args], cwd=self.root,
            check=True, capture_output=True,
            env=scrubbed_env(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date))


@pytest.fixture
def project(tmp_path):
    (tmp_path / "app.py").write_text(APP)  # outside the project, and as real as what is in it
    return Project(tmp_path / "proj")


def test_a_link_is_named_by_file_and_name(project):
    result = project.apply(
        "tests/test_app.py::test_run|src/app.py::App.run|tests|the only one",
        "src/app.py::main|src/app.py::App|calls|",
        "src/app.py::App.run|src/app.py::LIMIT|assumes|positive",
    )
    assert result == {"applied": 3, "new_links": 3, "new_nodes": 5, "skipped": []}
    assert project.links == [
        ("tests/test_app.py::test_run", "src/app.py::App.run", "tests"),
        ("src/app.py::main", "src/app.py::App", "calls"),
        ("src/app.py::App.run", "src/app.py::LIMIT", "assumes"),
    ]
    assert {k: (n["type"], n["line"]) for k, n in project.graph["nodes"].items()} == {
        "tests/test_app.py::test_run": ("test", 1), "src/app.py::App.run": ("function", 12),
        "src/app.py::main": ("function", 16), "src/app.py::App": ("class", 11),
        "src/app.py::LIMIT": ("constant", 1),
    }
    assert project.graph["edges"][0]["metadata"]["note"] == "the only one"


def test_a_method_is_the_one_in_its_class(project):
    project.apply("src/app.py::App.run|src/app.py::Base.run|diverges_from|")
    assert {k: n["line"] for k, n in project.graph["nodes"].items()} == {
        "src/app.py::App.run": 12, "src/app.py::Base.run": 7}


def test_what_it_adds_is_not_drift(project):
    project.apply("src/app.py::main|src/app.py::App.run|calls|", "src/app.py::App|src/app.py::LIMIT|assumes|")
    out = project.run("drift_check", "--project-root", ".")
    assert json.loads(out.stdout) == {"drifted": []}


def test_a_node_recon_named_its_own_way_is_the_same_node(project):
    """Recon writes `<module>:<function>`. A second node would split its links."""
    for node, name in (("app:App.run", "App.run"), ("test:tests/test_app.py::test_run", "test_run")):
        file = "src/app.py" if name == "App.run" else "tests/test_app.py"
        assert project.run("add_node", node, "function", file).returncode == 0
    result = project.apply("tests/test_app.py::test_run|src/app.py::App.run|tests|")
    assert (result["new_links"], result["new_nodes"]) == (1, 0)
    assert project.links == [("test:tests/test_app.py::test_run", "app:App.run", "tests")]


def test_a_whole_file_and_a_nodes_own_id_are_ends_too(project):
    assert project.run("add_node", "app:App", "class", "src/app.py").returncode == 0
    project.apply("tests/test_app.py|app:App|tests|")
    assert project.links == [("tests/test_app.py", "app:App", "tests")]


@pytest.mark.parametrize(("link", "reason"), [
    ("src/gone.py::main|src/app.py::App|calls|", "no file src/gone.py"),
    ("src/app.py::missing|src/app.py::App|calls|", "no missing in src/app.py"),
    ("src/app.py::main|src/app.py::Base.main|calls|", "no Base.main in src/app.py"),
    ("../app.py::main|src/app.py::App|calls|", "no file ../app.py"),
    ("src/app.py::main|src/app.py::App|uses|", "no edge type uses"),
    ("src/app.py::main|src/app.py::App", "want <from>|<to>|<type>|<note>"),
    ("src/app.py::App.run|tests/test_app.py::test_run|tests|", "from the test to the code"),
])
def test_a_link_the_code_does_not_bear_out_is_skipped_and_named(project, link, reason):
    good = "src/app.py::main|src/app.py::App|calls|"
    result = project.apply(link, good)
    assert result["applied"] == 1
    assert len(result["skipped"]) == 1
    assert link.rstrip("|") in result["skipped"][0] and reason in result["skipped"][0]
    assert sorted(project.graph["nodes"]) == ["src/app.py::App", "src/app.py::main"], "nothing half-added"


def test_applying_a_report_again_changes_nothing(project):
    link = "src/app.py::main|src/app.py::App|calls|why"
    project.apply(link)
    before = project.graph
    assert project.apply(link) == {"applied": 1, "new_links": 0, "new_nodes": 0, "skipped": []}
    assert project.graph == before


@pytest.mark.parametrize("written", [
    "- `src/app.py::main|src/app.py::App|calls|x`",
    "| src/app.py::main | src/app.py::App | calls | x |",
    "```\nsrc/app.py::main|src/app.py::App|calls|x\n```",
    "| from | to | type | note |\n|---|---|---|---|\n| src/app.py::main | src/app.py::App | calls | x |",
])
def test_the_ways_a_report_writes_a_line(project, written):
    result = project.apply(written, heading="### Proposed Edges (second pass)")
    assert (result["applied"], result["skipped"]) == (1, [])


def test_a_later_heading_ends_the_section(project):
    result = project.apply("src/app.py::main|src/app.py::App|calls|", "## Notes", "x|y|z")
    assert (result["applied"], result["skipped"]) == (1, [])


def test_nothing_to_propose_is_an_answer_and_no_section_is_not(project):
    assert project.apply("None.") == {"applied": 0, "new_links": 0, "new_nodes": 0, "skipped": []}
    project.write("bare.md", "# security\nNothing found.\n")
    for report in ("bare.md", "absent.md"):
        out = project.run("apply_edges", report)
        assert out.returncode == 1 and out.stdout == "" and report in out.stderr


class TestBlastRadiusSaysWhenItsGraphIsBehind:

    @pytest.fixture
    def seen(self, project):
        """A project whose graph looked at src/app.py on 2026-12-09."""
        project.git("init", "-q", "-b", "main")
        project.git("add", "src", "tests")
        project.git("commit", "-qm", "init")
        project.apply("src/app.py::main|src/app.py::App|calls|")
        graph = project.graph
        for node in graph["nodes"].values():
            node["last_audited"] = "2026-12-09"
        project.graph_path.write_text(json.dumps(graph))
        return project

    def _query(self, project):
        out = project.run("blast_radius", "src/app.py::main")
        assert json.loads(out.stdout) == ["src/app.py::App"], out.stderr
        return out.stderr

    def _commit(self, project, rel, date):
        with open(project.root / rel, "a", encoding="utf-8") as fh:
            fh.write("# more\n")
        project.git("add", rel, date=date)
        project.git("commit", "-qm", rel, date=date)

    def test_a_stale_graph_names_the_commits_it_has_not_seen(self, seen):
        self._commit(seen, "src/app.py", "2026-12-10T09:00:00")
        self._commit(seen, "src/app.py", "2026-12-20T09:00:00")
        said = self._query(seen)
        assert "src/app.py has 2 commits since 2026-12-09" in said

    def test_a_graph_that_has_seen_the_code_says_nothing(self, seen):
        self._commit(seen, "src/app.py", "2026-12-08T09:00:00")
        self._commit(seen, "tests/test_app.py", "2026-12-20T09:00:00")
        assert self._query(seen) == ""

    def test_applying_a_sweeps_links_brings_it_up_to_date(self, seen):
        self._commit(seen, "src/app.py", "2026-12-20T09:00:00")
        seen.apply("src/app.py::main|src/app.py::App|calls|")
        assert self._query(seen) == ""

    def test_outside_git_it_says_nothing(self, project):
        project.apply("src/app.py::main|src/app.py::App|calls|")
        assert self._query(project) == ""
