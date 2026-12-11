"""R0 runtime/setup preflight; intentionally not an implementation test."""
from importlib import import_module
from pathlib import Path
import os
import sys


def check_r0_preflight():
    assert sys.version_info >= (3, 11), "mt07 requires Python 3.11+"

    import pytest

    assert pytest.__version__.split(".", 1)[0] == "8", "pytest 8.x is required"

    app = Path(os.environ.get("REPOHEALTH_APP_DIR", "/app")).resolve()
    sys.path.insert(0, str(app))
    namespace = import_module("fluxslice")
    assert Path(namespace.__file__).resolve().is_relative_to(app)
    # The first task behavior is added in round 1. This check is also safe
    # during pytest collection because it runs only when called.
    assert not hasattr(namespace, "parse_flux_csv")


def test_r0_preflight():
    check_r0_preflight()


def main():
    check_r0_preflight()


if __name__ == "__main__":
    main()
