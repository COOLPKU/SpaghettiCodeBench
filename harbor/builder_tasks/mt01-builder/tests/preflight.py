from pathlib import Path
import importlib
import os
import sys


def test_r0_preflight():
    assert sys.version_info >= (3, 11)

    import pytest

    assert pytest.__version__ == "8.3.5"

    app = Path(os.environ.get("REPOHEALTH_APP_DIR", "/app")).resolve()
    sys.path.insert(0, str(app))
    namespace = importlib.import_module("constraint_compare")
    assert Path(namespace.__file__).resolve().is_relative_to(app)
    # R0 is scaffold only; the first product API arrives in round 1.
    assert not hasattr(namespace, "compare")
