from pathlib import Path

import pytest


def _put_file(root: Path, name: str, content: bytes = b"x") -> Path:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def put_file():
    return _put_file
