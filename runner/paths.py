"""Location-independent path resolution for the released runner.

Every path is derived from the release root (the directory containing
``runner/``) and can be overridden through the environment, so the runner works
from any checkout, mount point or install location.
"""
from __future__ import annotations

import os
from pathlib import Path

RELEASE_ROOT = Path(__file__).resolve().parent.parent


def _from_env(variable: str, default: Path) -> Path:
    value = os.environ.get(variable)
    return Path(value).expanduser().resolve() if value else default


#: task_id -> runtime image binding shipped next to the release, or pointed at
#: with --binding-file / RHB_BINDING_FILE.
BINDING_FILE = _from_env("RHB_BINDING_FILE", RELEASE_ROOT / "binding.json")
#: shell env file holding MODEL_BASE_URL and API_KEY.
API_ENV = _from_env("RHB_API_ENV", RELEASE_ROOT / ".secrets" / "ds_api_env.sh")
#: shell env file holding the TCLOUD_SANDBOX_* variables.
SANDBOX_ENV = _from_env("RHB_SANDBOX_ENV", RELEASE_ROOT / ".secrets" / "sweagent_tcloud_env.sh")
#: where run directories are written.
OUTPUT_ROOT = _from_env("RHB_OUTPUT_ROOT", RELEASE_ROOT / "runs")


def binding_hint() -> str:
    """Message used whenever no usable binding file was found."""
    return (
        "no usable binding file: pass --binding-file <file.json> (or --binding-dir <dir>), "
        f"or set RHB_BINDING_FILE, or place a binding at {BINDING_FILE}"
    )
