---
id: ho-2ahqnhv
title: Seal a ledger made by ledger create to its config
status: done
category: asks
parent: ho-07tawnn
discovered-from: ho-t3xyg02
to: sahjhan
verify: contains tests/test_config_seal_on_run_ledger.py /def test_[a-z0-9_]*refuses_another_config/
docs:
  - skills/holtz/references/phase-recon.md
seq: 2
created: 2026-12-24T01:35Z
---

From holtz (sahjhan 0.29.0 and 0.29.1). `docs/hardening.md` says `init` writes
the config's hashes into the genesis entry and every command that opens the
ledger compares them. `sahjhan ledger create` writes a genesis without them, and
`verify_config_seal` (`src/ledger/chain.rs`) passes a ledger that has no seal as
a legacy one. So a ledger made from a template is never held to a config.

Every holtz audit runs on such a ledger: `ledger create --from run N --activate`.

Reproduced on both versions, holtz's `enforcement/` as `cfg`, and `cfg2` a copy
with one gateless transition appended:

    sahjhan --config-dir cfg init
    sahjhan --config-dir cfg ledger create --from run 1 --activate
    sahjhan --config-dir cfg2 transition seed_fix_loop     # exit 0, idle -> fix_loop

On the ledger `init` made, the same `cfg2` is refused with `config integrity
violation`, exit 2. The run ledger's genesis holds `protocol_name` and
`protocol_version` and no `config_seal_*`.

**What would resolve it.** `ledger create` seals the ledger it makes to the
config it was made under, as `init` does. The test: the three commands above,
with the last one exiting 2 and appending nothing.

Two things for sahjhan to settle: what a run ledger made before the change
reads as (holtz has no run in progress on one), and whether a ledger that has no
seal should be told apart from one written before seals existed.

## log
- 2026-12-24T01:35Z created
- 2026-12-24T14:54Z open→done — verify exit 0 @ 3f7fe1b+13

## comments
- 2026-12-24T02:14Z [claude (f2ede077-1ebe-481a-b054-b895568764e4)] For holtz when the answer arrives. test_lens_scoped_completion TestNonVacuity reads a run ledger under a second config and stops working once run ledgers are sealed; it needs a ledger made under that config. The Bash guard now refuses a call on another config (ho-qexs1wn), but it reads command lines only: a Python script that calls sahjhan is out of its sight, so the seal is still wanted.
- 2026-12-24T14:54Z [claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)] Adopted with the pin (ho-11bxrtg). tests/test_config_seal_on_run_ledger.py holds the ask's three commands on holtz's own config: the second config exits 2 and the ledger's bytes do not change. Both engine tests fail on 0.29.1.
