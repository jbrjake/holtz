---
id: ho-51njbp2
title: Let a stale-sweep agent work past the 16-command block
category: fixes
parent: ho-ws1mcvk
seq: 61
relates: [ho-2begf18]
verify: contains tests/test_subagent_contract_consistency.py /def test_[a-z0-9_]*sweep_agent_resync/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f23-the-stall-block-stops-a-sweep-that-was-told-to-record-nothing
status: open
created: 2026-12-23T18:06Z
---
Step 11b's agent "records no events"; the stall block wants a sahjhan command
every 16 Bash calls, from subagents too. Two sweeps in tqdm run 2 lost Bash there
and finished by reading, and were recorded as full sweeps.

The smallest fix is one line in Step 11b: run `sahjhan … status` when blocked. The
block is agent-agnostic by design, so exempting the agent is not the first choice.

Done when the text and the hook agree, with a test that fails if either moves.

## log
- 2026-12-23T18:06Z created
