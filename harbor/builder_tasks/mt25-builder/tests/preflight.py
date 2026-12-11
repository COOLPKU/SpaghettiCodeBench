def test_r0_empty_scaffold_and_installed_toolchain():
    import importlib
    from pathlib import Path
    import sys

    import pytest

    assert sys.version_info >= (3, 11)
    assert getattr(pytest, "__version__", None)

    localtrack = importlib.import_module("localtrack")
    assert Path(localtrack.__file__).is_file()
    assert not hasattr(localtrack, "Tracker")
