"""A copy of the plugin whose protocol can be put straight into a state.

Most gate tests need a run sitting in `fix_loop` or `final_sweep`, and walking
there means satisfying every gate on the way, none of which is what the test
asserts. `sahjhan event state_transition` is not a way in: the engine refuses
to let `event` write its own records. So the copy declares transitions that have
no gates, and a test takes one::

    plugin = make_seeded_plugin(tmp_path)
    sah("transition", "seed_fix_loop")      # or sah(*seed("fix_loop"))

Everything else in the copy is the shipped file, byte for byte. Two rules of the
engine decide how it is used:

- `init` seals the ledger to its config, so a test uses the copy from `init` on.
- The daemon authenticates a hook by its path under `--config-dir`, so a daemon
  started on the copy trusts the copy's hooks and refuses the repo's. Run hooks
  and scripts from the copy, and name it in `CLAUDE_PLUGIN_ROOT`.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

#: `[tool.coverage.paths]` in pyproject.toml maps a directory of this name back
#: to the repo, so hooks run from the copy count as the repo's hooks.
PLUGIN_DIRNAME = "seeded-plugin"

#: The states a test may leave through a seed, and the ones it may enter.
SEED_FROM = ("idle", "recon", "fix_loop", "awaiting_clear", "all_perspectives_clean")
SEED_TO = (
    "merge_done", "fix_loop", "awaiting_clear", "pattern_analysis", "perspective_clean",
    "all_perspectives_clean", "final_sweep", "final_sweep_clean", "converged", "finalized",
)


def make_seeded_plugin(parent: str | os.PathLike[str]) -> Path:
    """Build the copy under ``parent`` and return its plugin root."""
    root = Path(parent) / PLUGIN_DIRNAME
    shutil.copytree(
        REPO_ROOT / "enforcement", root / "enforcement",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    for shared in ("bin", "hooks", "skills"):
        (root / shared).symlink_to(REPO_ROOT / shared, target_is_directory=True)
    with open(root / "enforcement" / "transitions.toml", "a", encoding="utf-8") as fh:
        for origin in SEED_FROM:
            for state in SEED_TO:
                fh.write(
                    f'\n[[transitions]]\nfrom = "{origin}"\nto = "{state}"\n'
                    f'command = "seed_{state}"\ngates = []\n'
                )
    return root


def seed(state: str) -> tuple[str, str]:
    """The sahjhan arguments that put a run in ``state``."""
    assert state in SEED_TO, f"no seed enters {state!r}; add it to SEED_TO"
    return "transition", f"seed_{state}"
