"""A render whose trigger the engine never fires is refused, not skipped.

SUMMARY.md was declared with ``trigger = "on_state"``. The engine has no such
trigger, `validate` called the config valid, and an audit converged and
finalized without the file (GitHub #91). sahjhan 0.29.1 refuses to load it.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "enforcement" / "hooks"))

pytestmark = [pytest.mark.integration]

SHIPPED = 'trigger = "on_event"\nevent_types = ["run_converged"]\n'
UNKNOWN = 'trigger = "on_state"\nstate = "converged"\n'


def _validate(config_dir: Path) -> subprocess.CompletedProcess[str]:
    from _resolve import ensure_sahjhan

    binary = ensure_sahjhan()
    if not binary:
        pytest.skip("sahjhan binary not available")
    return subprocess.run(
        [binary, "--config-dir", str(config_dir), "validate"],
        capture_output=True, text=True, timeout=60,
    )


def test_the_shipped_config_validates() -> None:
    result = _validate(REPO_ROOT / "enforcement")
    assert result.returncode == 0, result.stdout + result.stderr


def test_validate_refuses_a_trigger_nothing_fires(tmp_path: Path) -> None:
    config = tmp_path / "enforcement"
    shutil.copytree(REPO_ROOT / "enforcement", config)
    renders = config / "renders.toml"
    text = renders.read_text(encoding="utf-8")
    assert text.count(SHIPPED) == 1, "SUMMARY.md's render changed shape"
    renders.write_text(text.replace(SHIPPED, UNKNOWN), encoding="utf-8")

    result = _validate(config)

    said = result.stdout + result.stderr
    assert result.returncode != 0, f"a render nothing fires was accepted:\n{said}"
    assert "SUMMARY.md" in said and "on_state" in said, said
