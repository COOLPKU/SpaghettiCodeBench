"""Content identity for source and verifier evidence, without runtime dependencies."""
from __future__ import annotations

import hashlib
from pathlib import Path

IGNORED_PARTS = {"__pycache__", ".git", ".pytest_cache", ".venv", "dist", "build"}
IGNORED_SUFFIXES = (".pyc", ".pyo", ".egg-info")


def sha256_file(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def sha256_tree(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part in IGNORED_PARTS for part in relative.parts) or str(relative).endswith(IGNORED_SUFFIXES):
            continue
        if path.is_symlink():
            digest.update(b"symlink\0" + relative.as_posix().encode() + b"\0")
            digest.update(str(path.readlink()).encode() + b"\n")
        elif path.is_file():
            digest.update(relative.as_posix().encode() + b"\0")
            digest.update(sha256_file(path).encode("ascii") + b"\n")
    return digest.hexdigest()
