"""Runner-only R0 setup check; not a behavioral test for later rounds."""
from importlib import util
from pathlib import Path
import os
import sys


def run_preflight():
    if sys.version_info < (3, 11):
        raise RuntimeError("mt05 requires Python 3.11 or newer")

    try:
        import pytest
    except ImportError as exc:
        raise RuntimeError("pytest must be installed in the runner runtime") from exc

    try:
        pytest_major, pytest_minor = (int(part) for part in pytest.__version__.split(".")[:2])
    except (ValueError, TypeError) as exc:
        raise RuntimeError(f"unrecognized pytest version: {pytest.__version__!r}") from exc
    if not (8, 0) <= (pytest_major, pytest_minor) < (9, 0):
        raise RuntimeError(f"pytest 8.x is required, got {pytest.__version__}")

    app_dir = Path(os.environ.get("REPOHEALTH_APP_DIR", "/app")).resolve()
    router_path = app_dir / "router.py"
    spec = util.spec_from_file_location("mt05_r0_router", router_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load router namespace from {router_path}")
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)

    # R0 intentionally has no product API; keep these checks inside the function
    # so test collection succeeds before Router and Route have been implemented.
    if hasattr(module, "Router") or hasattr(module, "Route"):
        raise AssertionError("R0 router namespace must not define Router or Route")
    return {"python": sys.version.split()[0], "pytest": pytest.__version__, "router": str(router_path)}


if __name__ == "__main__":
    run_preflight()
