---
id: ho-k22fh14
title: "Pin sahjhan v0.29.0, which names the run a marker-resolved render belongs to"
status: done
category: fixes
parent: ho-z4x8jgy
discovered-from: ho-whmfx2g
verify: "all(lacks enforcement/hooks/_resolve.py /SAHJHAN_VERSION = \"0\\.28\\./, contains tests/test_render_names_the_run.py /def test_/)"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f9-status-names-the-protocol-as-the-project
seq: 11
created: 2026-12-07T23:36Z
relates: [ho-j0j2a5k]
---

Adopts ask ho-whmfx2g, answered by sahjhan v0.29.0 (sahjhan#sj-eeacq4g).
On 0.28.3 a render got `template_instance_id` only from `--ledger`; holtz
reaches run-N through the active-ledger marker, so every run-scoped render
(STATUS.md, PUNCHLIST.md, PUNCHLIST-ARCHIVE.md, DEFERRED.md, SUMMARY.md)
printed `**Run:** ?` all run (tqdm run-1 postmortem §F9).

Move the pin with `scripts/vendor-sahjhan.sh 0.29.0`, which moves
`_resolve.SAHJHAN_VERSION` and the four checksums. Check every vendored
binary against the release's SHA256SUMS, and `bin/sahjhan --version`
itself: `check_sahjhan_pin.py` exiting 0 says only that the places agree.

Add a test that drives the real binary with holtz's config: `ledger create
--from run 1 --activate`, `transition run_start`, a `finding` with no
`--ledger`, then each run-scoped render reads `**Run:** 1`, and so does
`sahjhan render`. RED on 0.28.3 first, and read why.

v0.29.0's other changes, to check against this config before committing:
- three field declarations now refuse to load (an undeclared `set`, a
  `pattern` that does not compile, an unknown field key);
- a relative `path_template` resolves against the project root, so `ledger
  create --from run N` from a subdirectory lands in `docs/holtz/runs/N`;
- `status` names the ledger it opened; `_protocol_cache.parse_status_text`
  reads its `Ledger:` line.

`set = "perspective"` on the eight `perspective` fields is ask ho-j0j2a5k's
adoption, a separate task after this one: 0.28.3 parses `set` and ignores
it, so it lands only once this pin has.

## log
- 2026-12-07T23:36Z created
- 2026-12-07T23:36Z open→doing — claimed by claude (5e46e032-e6d9-40c8-9dbd-47a280e79997)
- 2026-12-07T23:50Z doing→done — verify exit 0 @ 709a242+1
