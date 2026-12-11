#!/usr/bin/env python3
"""R0 setup preflight: verify tool discovery and that product APIs are absent."""
from pathlib import Path
import os
import shutil


def main() -> None:
    assert shutil.which("cc"), "C compiler is unavailable"
    assert shutil.which("make"), "make is unavailable"

    package_root = Path(__file__).resolve().parent.parent
    app = Path(os.environ.get("REPOHEALTH_APP_DIR", os.environ.get("SPCB_APP", package_root / "environment" / "app")))
    assert (app / "include").is_dir(), "empty include namespace is missing"
    assert (app / "src").is_dir(), "empty source namespace is missing"
    assert not (app / "include" / "sparse_pde.h").exists(), "R0 unexpectedly has the product API header"
    assert not list((app / "src").glob("*.c")), "R0 unexpectedly has product implementation files"


if __name__ == "__main__":
    main()
