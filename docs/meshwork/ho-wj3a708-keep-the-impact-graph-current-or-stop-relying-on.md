---
id: ho-wj3a708
title: "Keep the impact graph current, or stop relying on it after recon"
category: fixes
parent: ho-tk3yh0c
seq: 43
relates: [ho-eyqqmc0, ho-z0nkgd6]
verify: contains tests/test_impact_graph.py /def test_[a-z0-9_]*stale_graph/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f29-the-impact-graph-froze-on-the-second-day
status: blocked
created: 2026-12-23T18:40Z
blocked-reason: a question for the director
director-question: "The impact graph was last written on day two of tqdm run 2 and then queried 559 times. What should keep it current? Suggested: drop update_risk, which nobody ran, and have Step 14 apply the edges each lens sweep proposes. The alternatives are to have fix_commit refresh it, or to stop using the graph after recon."
---
`impact-graph-operations.md:107` wants `update_risk` after each fix. It was never
run: all 195 nodes ended at risk 0. The file was last written 2026-12-09 06:34Z,
while `tqdm/` grew by a third, and 559 blast-radius queries went to it over two
weeks. Lens sweeps proposed new edges that no step applies.

Open, the owner's call: have `fix_commit` refresh it, have Step 14 apply proposed
edges, or drop what nobody uses.

Done when a query against a graph older than the code it describes says so, and
the taught upkeep is what the gates or hooks do.

## log
- 2026-12-23T18:40Z created
- 2026-12-25T00:59Z open→blocked — a question for the director: The impact graph was last written on day two of tqdm run 2 and then queried 559 times. What should keep it current? Suggested: drop update_risk, which nobody ran, and have Step 14 apply the edges each lens sweep proposes. The alternatives are to have fix_commit refresh it, or to stop using the graph after recon.

## comments
- 2026-12-25T00:49Z [claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)] From the replay for ho-eyqqmc0 (2026-12-24): with file names and the worktree graph fixed, three source files in tqdm run 2 would still widen an `affected` run because the graph has no `tests` edge to them: `tqdm/contrib/discord.py` 21 of 208 runs, `tqdm/contrib/telegram.py` 4, `tqdm/autonotebook.py` 3.
