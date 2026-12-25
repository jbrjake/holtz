#!/usr/bin/env python3
"""
Holtz Impact Graph — Knowledge graph for code entity relationships.

Persists as JSON at docs/holtz/impact-graph.json. Encodes relationships
between code entities discovered during auditing.

Usage: python3 impact_graph.py <command> [args]
"""
# `from __future__ import annotations` makes the PEP 604 `X | Y` type hints
# below lazy (strings), so this script imports and runs on Python 3.9 — the
# version many host `python3`s resolve to. Without it, `int | None` in the
# signatures raises TypeError at import on <3.10, and the audit_complete gate
# (`snapshot_compare` runs this script) fails with an opaque "stdout is not
# valid JSON" — an env problem masquerading as a data problem (issue #59).
from __future__ import annotations

import argparse
import difflib
import json
import math
import os
import posixpath
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

DEFAULT_GRAPH_PATH = Path("docs/holtz/impact-graph.json")
DRIFT_LINE_THRESHOLD = 10

# Patterns for finding entity definitions by language
ENTITY_PATTERNS: dict[str, list[str]] = {
    "function": [
        r"^[ \t]*(?:async[ \t]+)?def[ \t]+{name}[ \t]*\(",
        r"^[ \t]*(?:export[ \t]+)?(?:async[ \t]+)?function[ \t]+{name}[ \t]*[\(<]",
        r"^[ \t]*func[ \t]+{name}[ \t]*[\(<]",
    ],
    "class": [
        r"^[ \t]*class[ \t]+{name}\b",
    ],
    "constant": [
        r"^[ \t]*(?:(?:export|const|let|var)[ \t]+)*{name}[ \t]*(?::[^=]*)?=(?!=)",
    ],
    "test": [
        r"^[ \t]*(?:async[ \t]+)?def[ \t]+{name}[ \t]*\(",
        r"^[ \t]*(?:export[ \t]+)?(?:async[ \t]+)?function[ \t]+{name}[ \t]*[\(<]",
        r"^[ \t]*func[ \t]+{name}[ \t]*[\(<]",
    ],
}


EDGE_TYPES = (
    "imports", "calls", "tests", "assumes", "diverges_from", "shares_pattern", "co_fixed",
)

_TEST_PATH = re.compile(r"(^|[/_.])(tests?|specs?)([/_.]|$)", re.IGNORECASE)


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def find_entity(text: str, name: str, kinds: tuple[str, ...]) -> tuple[int, str] | None:
    """The line ``name`` is defined on and which of ``kinds`` it is.

    ``Class.method`` is the first ``method`` indented under ``Class``.
    """
    lines = text.splitlines()
    *scopes, last = name.split(".")
    start, end, is_a = 0, len(lines), ""
    for part, allowed in [*((s, ("class", "function")) for s in scopes), (last, kinds)]:
        patterns = [
            (kind, re.compile(p.format(name=re.escape(part))))
            for kind in allowed for p in ENTITY_PATTERNS[kind]
        ]
        found = next(
            ((i, kind) for i in range(start, end)
             for kind, pattern in patterns if pattern.search(lines[i])),
            None,
        )
        if found is None:
            return None
        at, is_a = found
        start, depth = at + 1, _indent(lines[at])
        # `)` alone closes a signature written over several lines.
        end = next((i for i in range(start, end) if lines[i].strip()
                    and _indent(lines[i]) <= depth and not lines[i].lstrip().startswith(")")), end)
    return start, is_a


def proposed_links(report: str) -> list[str] | None:
    """The lines under a report's ``Proposed Edges`` headings, or None without one."""
    links: list[str] | None = None
    reading = False
    for line in report.splitlines():
        if re.match(r"#+[ \t]", line):
            reading = "proposed edges" in line.lower()
            if reading:
                links = links or []
            continue
        link = line.strip().lstrip("-* ").strip("`| ")
        header = re.match(r"from[ \t]*\|[ \t]*to[ \t]*\|", link, re.IGNORECASE)
        if reading and links is not None and "|" in link and not header and link.strip("|-: "):
            links.append(link)
    return links


class ImpactGraph:
    """In-memory knowledge graph with JSON persistence."""

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path else DEFAULT_GRAPH_PATH
        self.nodes: dict[str, dict] = {}
        self.edges: list[dict] = []

    # Minimum keys required for edges and nodes to be usable by graph methods.
    _REQUIRED_EDGE_KEYS = {"source", "target", "type"}
    _REQUIRED_NODE_KEYS = {"id", "type", "file"}

    def load(self) -> None:
        """Load graph from JSON file. Handles missing, empty, or corrupt files.

        Individual node/edge entries that are not dicts or are missing required
        keys are silently dropped to prevent KeyError crashes in downstream
        methods (neighbors, blast_radius, stats, risk_hotspots, etc.).
        """
        if not self.path.exists():
            return
        try:
            text = self.path.read_text().strip()
            if not text:
                return
            data = json.loads(text)
            nodes = data.get("nodes")
            edges = data.get("edges")
            if isinstance(nodes, dict):
                self.nodes = {
                    k: v for k, v in nodes.items()
                    if isinstance(v, dict) and self._REQUIRED_NODE_KEYS.issubset(v)
                }
            else:
                self.nodes = {}
            if isinstance(edges, list):
                self.edges = [
                    e for e in edges
                    if isinstance(e, dict) and self._REQUIRED_EDGE_KEYS.issubset(e)
                ]
            else:
                self.edges = []
        except (json.JSONDecodeError, AttributeError) as exc:
            print(f"WARNING: corrupt graph file {self.path}, resetting to empty: {exc}", file=sys.stderr)
            self.nodes = {}
            self.edges = []

    def save(self) -> None:
        """Write graph to JSON file atomically via temp file + rename."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {"nodes": self.nodes, "edges": self.edges}
        fd, tmp_path = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
        closed = False
        try:
            os.write(fd, (json.dumps(data, indent=2) + "\n").encode())
            os.close(fd)
            closed = True
            os.replace(tmp_path, str(self.path))
        except BaseException:
            if not closed:
                os.close(fd)
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

    def add_node(self, node_id: str, node_type: str, file: str, line: int | None = None) -> dict:
        """Add or update a node. Preserves risk_score, increments audit_count on update."""
        today = date.today().isoformat()
        if node_id in self.nodes:
            node = self.nodes[node_id]
            node["type"] = node_type
            node["file"] = file
            node["line"] = line
            node["last_audited"] = today
            node["audit_count"] = node.get("audit_count", 1) + 1
        else:
            self.nodes[node_id] = {
                "id": node_id,
                "type": node_type,
                "file": file,
                "line": line,
                "last_audited": today,
                "audit_count": 1,
                "risk_score": 0.0,
            }
        return self.nodes[node_id]

    def add_edge(
        self,
        source: str,
        target: str,
        edge_type: str,
        note: str | None = None,
        confidence: str | None = None,
        discovered: str | None = None,
    ) -> dict:
        """Add or update an edge. Deduplicates on (source, target, type) tuple."""
        if source not in self.nodes:
            raise KeyError(f"Source node '{source}' does not exist")
        if target not in self.nodes:
            raise KeyError(f"Target node '{target}' does not exist")

        for edge in self.edges:
            if edge["source"] == source and edge["target"] == target and edge["type"] == edge_type:
                meta = edge.get("metadata")
                if not isinstance(meta, dict):
                    meta = {}
                    edge["metadata"] = meta
                if note is not None:
                    meta["note"] = note
                if confidence is not None:
                    meta["confidence"] = confidence
                if discovered is not None:
                    meta["discovered"] = discovered
                return edge

        metadata: dict = {
            "discovered": discovered or date.today().isoformat(),
            "confidence": confidence or "medium",
        }
        if note is not None:
            metadata["note"] = note
        edge = {"source": source, "target": target, "type": edge_type, "metadata": metadata}
        self.edges.append(edge)
        return edge

    def _end_of_link(self, end: str, root: Path) -> tuple[str, dict]:
        """The node one end of a proposed link names, and how to add it if it is new.

        An end is ``path/to/file.py::name``, a file, or a node's own id. Raises
        ValueError when the code has no such thing.
        """
        if end in self.nodes:
            return end, {}
        path, _, name = end.partition("::")
        path = posixpath.normpath(path)
        if path.startswith(("..", "/")) or not (root / path).is_file():
            raise ValueError(f"no file {path}")
        for node_id, node in self.nodes.items():
            own = node_id.rsplit("::", 1)[-1] if "::" in node_id else node_id.partition(":")[2]
            if node["file"] == path and own == name:
                return node_id, {}
        if not name:
            return path, {"node_type": "module", "file": path}
        text = (root / path).read_text(encoding="utf-8", errors="replace")
        found = find_entity(text, name, ("function", "class", "constant"))
        if found is None:
            raise ValueError(f"no {name} in {path}")
        line, kind = found
        if kind == "function" and _TEST_PATH.search(path):
            kind = "test"
        return f"{path}::{name}", {"node_type": kind, "file": path, "line": line}

    def apply_links(self, links: list[str], root: Path) -> dict:
        """Add each ``<from>|<to>|<type>|<note>`` that the code bears out."""
        nodes, edges, applied = len(self.nodes), len(self.edges), 0
        skipped: list[str] = []
        for link in links:
            parts = [part.strip(" `") for part in link.split("|", 3)]
            try:
                if len(parts) < 3:
                    raise ValueError("want <from>|<to>|<type>|<note>")
                if parts[2] not in EDGE_TYPES:
                    raise ValueError(f"no edge type {parts[2]}; one of {', '.join(EDGE_TYPES)}")
                ends = [self._end_of_link(part, root) for part in parts[:2]]
                source, target = (
                    new.get("file") or self.nodes[node_id]["file"] for node_id, new in ends
                )
                if parts[2] == "tests" and _TEST_PATH.search(target) and not _TEST_PATH.search(source):
                    raise ValueError("a tests link goes from the test to the code")
            except ValueError as exc:
                skipped.append(f"{link} -- {exc}")
                continue
            for node_id, new in ends:
                if new and node_id not in self.nodes:
                    self.add_node(node_id, **new)
                self.nodes[node_id]["last_audited"] = date.today().isoformat()
            self.add_edge(ends[0][0], ends[1][0], parts[2], note=parts[3] if parts[3:] else None)
            applied += 1
        return {
            "applied": applied, "new_links": len(self.edges) - edges,
            "new_nodes": len(self.nodes) - nodes, "skipped": skipped,
        }

    def neighbors(self, node_id: str, types: list[str] | None = None) -> list[str]:
        """Direct outgoing neighbors, optionally filtered by edge type."""
        if node_id not in self.nodes:
            return []
        type_set = set(types) if types is not None else None
        result: set[str] = set()
        for edge in self.edges:
            if edge["source"] == node_id and (type_set is None or edge["type"] in type_set):
                result.add(edge["target"])
        return sorted(result)

    def blast_radius(self, node_id: str, depth: int = 2, types: list[str] | None = None) -> list[str]:
        """Bidirectional BFS to depth, optionally filtered by edge type.

        The starting node is excluded from results unless it has a self-edge
        matching the type filter.
        """
        if node_id not in self.nodes or depth <= 0:
            return []

        type_set = set(types) if types is not None else None
        visited: set[str] = {node_id}
        result: set[str] = set()

        # Self-edge: include origin if it has a direct self-loop
        if any(
            e["source"] == node_id and e["target"] == node_id
            and (type_set is None or e["type"] in type_set)
            for e in self.edges
        ):
            result.add(node_id)

        frontier: set[str] = {node_id}
        for _ in range(depth):
            next_frontier: set[str] = set()
            for node in frontier:
                for edge in self.edges:
                    if type_set is not None and edge["type"] not in type_set:
                        continue
                    if edge["source"] == node:
                        neighbor = edge["target"]
                    elif edge["target"] == node:
                        neighbor = edge["source"]
                    else:
                        continue
                    if neighbor not in visited:
                        visited.add(neighbor)
                        next_frontier.add(neighbor)
                        result.add(neighbor)
            frontier = next_frontier
            if not frontier:
                break

        return sorted(result)

    def risk_hotspots(self, top: int = 10) -> list[dict]:
        """Nodes sorted by risk_score descending, alphabetical ID tiebreaker."""
        nodes = list(self.nodes.values())
        nodes.sort(key=lambda n: (-n.get("risk_score", 0.0), n["id"]))
        return nodes[:max(0, top)]

    def update_risk(self, node_id: str, delta: float) -> dict:
        """Adjust risk_score, clamped to [0.0, 1.0]."""
        if not math.isfinite(delta):
            raise ValueError(f"delta must be finite, got {delta}")
        if node_id not in self.nodes:
            raise KeyError(f"Node '{node_id}' does not exist")
        node = self.nodes[node_id]
        new_score = node.get("risk_score", 0.0) + delta
        node["risk_score"] = max(0.0, min(1.0, new_score))
        return node

    def stats(self) -> dict:
        """Return graph statistics."""
        edge_types: dict[str, int] = {}
        for edge in self.edges:
            t = edge["type"]
            edge_types[t] = edge_types.get(t, 0) + 1
        return {
            "nodes": len(self.nodes),
            "edges": len(self.edges),
            "edge_types": edge_types,
        }

    def prune_node(self, node_id: str) -> dict:
        """Remove node and all connected edges. Return removed edges."""
        if node_id not in self.nodes:
            raise KeyError(f"Node '{node_id}' does not exist")
        del self.nodes[node_id]
        removed = [e for e in self.edges if e["source"] == node_id or e["target"] == node_id]
        self.edges = [e for e in self.edges if e["source"] != node_id and e["target"] != node_id]
        return {"removed_edges": removed}

    def prune_missing(self, project_root: Path) -> dict:
        """Remove nodes whose backing files no longer exist."""
        to_remove = []
        for node_id, node in self.nodes.items():
            file_path = project_root / node["file"]
            if not file_path.exists():
                to_remove.append(node_id)

        removed_edges = 0
        for node_id in to_remove:
            result = self.prune_node(node_id)
            removed_edges += len(result.get("removed_edges", []))

        return {"removed_nodes": to_remove, "removed_edges": removed_edges}

    def drift_check(self, project_root: Path) -> dict:
        """Flag nodes whose file exists but entity is missing or relocated."""
        drifted: list[dict] = []

        for node_id, node in sorted(self.nodes.items()):
            node_type = node["type"]
            if node_type in ("module", "config", "doc"):
                continue
            if "::" not in node_id:
                continue

            entity_name = node_id.split("::", 1)[1]
            file_path = project_root / node["file"]

            if not file_path.exists():
                continue

            try:
                content = file_path.read_text()
            except (OSError, UnicodeDecodeError):
                continue

            kind = node_type if node_type in ENTITY_PATTERNS else "function"
            found = find_entity(content, entity_name, (kind,))
            found_line = found[0] if found else None

            if found_line is None:
                drifted.append({"id": node_id, "reason": "entity_missing"})
            elif node["line"] is not None and abs(found_line - node["line"]) > DRIFT_LINE_THRESHOLD:
                drifted.append({
                    "id": node_id,
                    "reason": "line_shifted",
                    "old_line": node["line"],
                    "new_line": found_line,
                })

        return {"drifted": drifted}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Holtz Impact Graph")
    parser.add_argument("--graph", default=str(DEFAULT_GRAPH_PATH), help="Path to graph JSON file")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("add_node")
    p.add_argument("id")
    p.add_argument("type")
    p.add_argument("file")
    p.add_argument("--line", type=int, default=None)

    p = sub.add_parser("add_edge")
    p.add_argument("source")
    p.add_argument("target")
    p.add_argument("type")
    p.add_argument("--note", default=None)
    p.add_argument("--confidence", default=None)

    p = sub.add_parser("apply_edges", help="Add the links under a report's Proposed Edges heading")
    p.add_argument("reports", nargs="+")

    p = sub.add_parser("neighbors")
    p.add_argument("id")
    p.add_argument("--type", dest="types", default=None, help="Comma-separated edge types")

    p = sub.add_parser("blast_radius")
    p.add_argument("id")
    p.add_argument("--depth", type=int, default=2)
    p.add_argument("--type", dest="types", default=None, help="Comma-separated edge types")

    p = sub.add_parser("risk_hotspots")
    p.add_argument("--top", type=int, default=10)

    p = sub.add_parser("update_risk")
    p.add_argument("id")
    p.add_argument("delta", type=float)

    sub.add_parser("stats")

    p = sub.add_parser("prune_node")
    p.add_argument("id")

    p = sub.add_parser("prune_missing")
    p.add_argument("--project-root", required=True)

    p = sub.add_parser("drift_check")
    p.add_argument("--project-root", required=True)

    return parser


def _find_graph(arg: str) -> Path:
    """The graph ``--graph`` names, from a linked worktree too.

    A fixer runs in its own worktree, which has no ``docs/holtz`` when the
    project does not track it. The audit's graph is in the main checkout.
    """
    path = Path(arg)
    if path.is_absolute() or path.exists():
        return path
    try:
        common = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return path
    audited = Path(common.stdout.strip()).parent / path
    return audited if common.returncode == 0 and audited.exists() else path


def _unseen_commits(g: ImpactGraph, node_id: str) -> str:
    """A warning when the node's file has changed since the graph last looked at it."""
    path = g.nodes[node_id]["file"]
    seen = max(str(n.get("last_audited") or "") for n in g.nodes.values() if n["file"] == path)
    if not seen:
        return ""
    try:
        since = subprocess.run(
            ["git", "rev-list", "--count", f"--since={seen}T23:59:59", "HEAD", "--", f":(top){path}"],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    count = since.stdout.strip()
    if since.returncode or count in ("", "0"):
        return ""
    return (
        f"warning: {path} has {count} commits since {seen}, when this graph last looked at it. "
        "Links made since are missing here: search the code for what uses the node too."
    )


def _no_such_node(g: ImpactGraph, node_id: str) -> str:
    """Why a query about ``node_id`` has no answer, with the ids it may mean."""
    if not g.path.exists():
        return f"no graph at {g.path.absolute()}. Name the audited checkout's with --graph."
    near = sorted(n for n, node in g.nodes.items() if node["file"] == node_id)
    near = near or difflib.get_close_matches(node_id, g.nodes, n=5, cutoff=0.5)
    listed = f" Nearest: {', '.join(near[:10])}." if near else ""
    return (
        f"no node '{node_id}' in {g.path}, so its blast radius is unknown, not empty."
        f"{listed} Query the node that holds the change, or add it with add_node."
    )


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    g = ImpactGraph(_find_graph(args.graph))
    g.load()

    if args.command == "add_node":
        result = g.add_node(args.id, args.type, args.file, line=args.line)
        g.save()
        print(json.dumps(result, indent=2))

    elif args.command == "add_edge":
        try:
            result = g.add_edge(args.source, args.target, args.type, note=args.note, confidence=args.confidence)
        except KeyError as exc:
            print(json.dumps({"error": str(exc)}), file=sys.stderr)
            sys.exit(1)
        g.save()
        print(json.dumps(result, indent=2))

    elif args.command == "apply_edges":
        links: list[str] = []
        for report in args.reports:
            path = Path(report)
            found = proposed_links(path.read_text(encoding="utf-8")) if path.is_file() else None
            if found is None:
                why = "has no `Proposed Edges` heading" if path.is_file() else "does not exist"
                print(json.dumps({"error": f"{report} {why}"}), file=sys.stderr)
                sys.exit(1)
            links += found
        result = g.apply_links(links, Path.cwd())
        if result["applied"]:
            g.save()
        print(json.dumps(result, indent=2))

    elif args.command == "neighbors":
        types = args.types.split(",") if args.types else None
        neighbors = g.neighbors(args.id, types=types)
        print(json.dumps(neighbors, indent=2))

    elif args.command == "blast_radius":
        if args.id not in g.nodes:
            print(json.dumps({"error": _no_such_node(g, args.id)}), file=sys.stderr)
            sys.exit(1)
        types = args.types.split(",") if args.types else None
        radius = g.blast_radius(args.id, depth=args.depth, types=types)
        print(json.dumps(radius, indent=2))
        if warning := _unseen_commits(g, args.id):
            print(warning, file=sys.stderr)

    elif args.command == "risk_hotspots":
        hotspots = g.risk_hotspots(top=args.top)
        print(json.dumps(hotspots, indent=2))

    elif args.command == "update_risk":
        try:
            result = g.update_risk(args.id, args.delta)
        except (KeyError, ValueError) as exc:
            print(json.dumps({"error": str(exc)}), file=sys.stderr)
            sys.exit(1)
        g.save()
        print(json.dumps(result, indent=2))

    elif args.command == "stats":
        print(json.dumps(g.stats(), indent=2))

    elif args.command == "prune_node":
        try:
            result = g.prune_node(args.id)
        except KeyError as exc:
            print(json.dumps({"error": str(exc)}), file=sys.stderr)
            sys.exit(1)
        g.save()
        print(json.dumps({"removed_edges": len(result["removed_edges"])}, indent=2))

    elif args.command == "prune_missing":
        result = g.prune_missing(Path(args.project_root))
        g.save()
        print(json.dumps(result, indent=2))

    elif args.command == "drift_check":
        result = g.drift_check(Path(args.project_root))
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
