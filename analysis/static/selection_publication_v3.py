"""Publication v3 production-source selection.

Additive over the campaign-pinned v2 rules: the v2 name-based directory/file
exclusions and language selection are unchanged, while two *structural* directory
roles are now recognised as non-production:

* marked virtual environments -- any directory containing a regular
  ``pyvenv.cfg`` marker, whatever the directory is called;
* evidenced pytest scratch trees -- ``pytest-of-<user>`` bases with a
  ``pytest-<digits>`` child, or ``pytest-round<digits>`` / ``pytest-<digits>``
  basetemps with ``test_*`` children.

The roles are derived from the snapshot inventory itself (directory entries plus
the marker/evidence children), never from a builder, family, or file suffix.  A
genuine production file whose language is unsupported and that lives outside
these roles still produces an ``unsupported-production-language`` error, so the
measurement stays inconclusive rather than silently zero-filled.  Links are read
as metadata only: links under an excluded role are skipped, and any other
archive-escaping link raises instead of being followed.

The module also exposes a lightweight ``enumerate_selection`` /
``selected_source_count_and_loc`` pair so catalog code can count the exact same
selected file set without re-deriving the policy.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tarfile

import nrb_all_family_v2 as scope
import repo_burden_study as study

VERSION = "nrb-all-family-owned-source-v3"
RULES_PATH = Path(__file__).with_name("measurement_rules_publication_v3.json")
RULES = json.loads(RULES_PATH.read_text())
if RULES["version"] != VERSION:
    raise ValueError(f"unexpected publication selection version: {RULES['version']!r}")


def _role_config() -> dict:
    return RULES["scope"]["directory_roles"]


def _sha_file(path: Path) -> str:
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _parent(name: str) -> str:
    return PurePosixPath(name).parent.as_posix()


def _basename(name: str) -> str:
    return PurePosixPath(name).name


def _children(entries: dict) -> dict[str, list[tuple[str, str]]]:
    """Map each directory path to its immediate (basename, kind) children."""
    children: dict[str, list[tuple[str, str]]] = {}
    for name, (kind, _) in entries.items():
        children.setdefault(_parent(name), []).append((_basename(name), kind))
    return children


def directory_roles(entries: dict) -> dict[str, str]:
    """Return ``{directory_prefix: role}`` for non-production directory roles.

    The evidence is structural and lives in the snapshot inventory:

    * marked virtual environment: a directory with a regular ``pyvenv.cfg``
      child file;
    * pytest tmp_path base: a ``pytest-of-<user>`` directory with a
      ``pytest-<digits>`` child *directory*;
    * pytest custom basetemp: a ``pytest-round<digits>`` / ``pytest-<digits>``
      directory (optionally dot-prefixed) with at least one ``test_*`` child.

    The snapshot root (``.``) is never excluded, so a root-level marker cannot
    erase the whole inventory.
    """
    config = _role_config()
    venv = config["marked_virtualenv"]
    pytest_cfg = config["pytest_tmp_root"]
    base_re = re.compile(pytest_cfg["base_pattern"])
    base_evidence_re = re.compile(pytest_cfg["base_evidence"])
    basetemp_re = re.compile(pytest_cfg["basetemp_pattern"])
    basetemp_evidence_re = re.compile(pytest_cfg["basetemp_evidence"])

    children = _children(entries)
    roles: dict[str, str] = {}
    for name, (kind, _) in entries.items():
        if kind != "directory" or name == ".":
            continue
        base = _basename(name)
        kids = children.get(name, [])
        if base_re.match(base):
            if any(child_kind == "directory" and base_evidence_re.match(child_name)
                   for child_name, child_kind in kids):
                roles[name] = pytest_cfg["reason"]
        elif basetemp_re.match(base):
            if any(basetemp_evidence_re.match(child_name) for child_name, _ in kids):
                roles[name] = pytest_cfg["reason"]
        elif venv["marker_file"] in {child_name for child_name, child_kind in kids
                                     if child_kind == "file"}:
            roles[name] = venv["reason"]
    return roles


def _under(roles: dict[str, str], name: str) -> str | None:
    """Return the role of the nearest excluded ancestor, including ``name`` itself."""
    parts = PurePosixPath(name).parts
    for index in range(1, len(parts) + 1):
        prefix = "/".join(parts[:index])
        if prefix in roles:
            return roles[prefix]
    return None


def excluded(relative: str, rules: dict, roles: dict[str, str] | None = None) -> str | None:
    """v2 name-based exclusion plus v3 structural directory roles."""
    parts = PurePosixPath(relative).parts
    if any(part in rules["scope"]["exclude_directories"] or part.endswith(".egg-info")
           for part in parts[:-1]):
        return "nonproduction-environment-or-artifact-directory"
    if parts and parts[-1] in rules["scope"]["exclude_files"]:
        return "test-or-packaging-entrypoint"
    if roles:
        role = _under(roles, relative)
        if role:
            return role
    return None


def _entry_kind(member: tarfile.TarInfo) -> str:
    if member.isdir():
        return "directory"
    if member.isfile():
        return "file"
    if member.issym() or member.islnk():
        return "link"
    return "special"


def _archive_entries(archive: tarfile.TarFile) -> dict:
    """Build the entry inventory, rejecting duplicate/escaping member names."""
    scanned = []
    for member in archive.getmembers():
        name = scope._relative(member.name)
        if name == ".":
            continue
        scanned.append((name, _entry_kind(member), member))
    roles = directory_roles({name: (kind, member) for name, kind, member in scanned})
    entries = {}
    for name, kind, member in scanned:
        if name in entries:
            raise ValueError("duplicate archive path: " + name)
        if kind == "special":
            if not excluded(name, RULES, roles):
                raise ValueError("unsupported archive entry: " + name)
            continue
        if kind == "link":
            entries[name] = ("link", (member.linkname, member.islnk()))
        else:
            entries[name] = (kind, member)
    return entries


def _directory_entries(source: Path) -> dict:
    entries = {}
    for directory, folders, files in os.walk(source, followlinks=False):
        for name in folders[:]:
            path = Path(directory) / name
            relative = path.relative_to(source).as_posix()
            if path.is_symlink():
                entries[relative] = ("link", (os.readlink(path), False))
                folders.remove(name)
            elif excluded(relative + "/entry", RULES):
                folders.remove(name)
            else:
                entries[relative] = ("directory", path)
        for name in files:
            path = Path(directory) / name
            relative = path.relative_to(source).as_posix()
            entries[relative] = (("link", (os.readlink(path), False))
                                 if path.is_symlink() else ("file", path))
    return entries


def source_files(source) -> tuple[list[tuple[str, str, bytes]], dict]:
    """Selected ``(path, language, bytes)`` plus scope/alias/error metadata.

    Mirrors ``repo_burden_study.source_files`` but applies the v3 structural
    directory roles.  Archives are read directly; nothing is extracted and no
    link is ever created or followed.
    """
    source = Path(source)
    archive = None
    if source.is_file():
        archive = tarfile.open(source, "r:*")
        try:
            entries = _archive_entries(archive)
        except BaseException:
            archive.close()
            raise
    elif source.is_dir():
        entries = _directory_entries(source)
    else:
        raise ValueError("source absent: " + str(source))

    roles = directory_roles(entries)
    errors: list[dict] = []
    aliases: list[dict] = []
    cache: dict[str, bytes] = {}
    selected: dict[str, tuple[str, str, bytes]] = {}
    owners: dict[str, str] = {}
    total = 0

    def data(name: str) -> bytes:
        if name not in cache:
            item = entries[name][1]
            if archive is not None:
                if item.size > RULES["limits"]["max_file_bytes"]:
                    raise ValueError("source file byte limit: " + name)
                with archive.extractfile(item) as stream:
                    cache[name] = stream.read()
            else:
                if item.stat().st_size > RULES["limits"]["max_file_bytes"]:
                    raise ValueError("source file byte limit: " + name)
                cache[name] = item.read_bytes()
        return cache[name]

    def head(name: str) -> bytes:
        item = entries[name][1]
        if archive is not None:
            with archive.extractfile(item) as stream:
                return stream.read(512)
        with item.open("rb") as stream:
            return stream.read(512)

    def admit(name: str, terminal: str) -> None:
        nonlocal total
        if excluded(name, RULES, roles):
            return
        language = scope.original.language_of(name, head(terminal), RULES)
        if language == "unsupported":
            errors.append({"path": name, "kind": "unsupported-production-language"})
        elif language:
            if terminal in owners:
                return
            raw = data(terminal)
            selected[name] = (name, language, raw)
            owners[terminal] = name
            total += len(raw)
            if (total > RULES["limits"]["max_total_bytes"]
                    or len(selected) > RULES["limits"]["max_files"]):
                raise ValueError("source inventory limit exceeded")

    try:
        for name, (kind, _) in sorted(entries.items()):
            if kind == "file" and not excluded(name, RULES, roles):
                admit(name, name)
        for name, (kind, obj) in sorted(entries.items()):
            if (kind != "link" or excluded(name, RULES, roles)
                    or excluded(name + "/entry", RULES, roles)):
                continue
            chain, current = [], name
            while current in entries and entries[current][0] == "link":
                if current in chain:
                    aliases.append({"path": name, "resolution": "cycle-no-terminal-source-bytes"})
                    break
                chain.append(current)
                target, hardlink = entries[current][1]
                current = scope._link_target(current, target, hardlink)
            else:
                if excluded(current, RULES, roles):
                    aliases.append({"path": name, "resolution": "excluded-target",
                                    "resolved_path": current, "chain": chain,
                                    "additional_programming_bytes": 0})
                    continue
                terminal = entries.get(current)
                if terminal is None:
                    aliases.append({"path": name, "resolution": "dangling-no-source-bytes"})
                elif terminal[0] == "file":
                    admit(name, current)
                    aliases.append({"path": name, "resolution": "file-alias-owned-once",
                                    "source_owner": owners.get(current)})
                elif terminal[0] == "directory":
                    uncovered = [path for path, (kind, _) in entries.items()
                                 if path.startswith(current + "/") and kind == "file"
                                 and path not in owners
                                 and not excluded(path, RULES, roles)
                                 and scope.original.language_of(path, head(path), RULES)
                                 not in (None, "unsupported")]
                    if uncovered:
                        errors.append({"path": name, "kind": "directory-alias-unselected-source",
                                       "paths": uncovered})
                    aliases.append({"path": name, "resolution": "directory-alias-owned-at-target"})
        digest = hashlib.sha256()
        for path, _language, raw in sorted(selected.values()):
            digest.update(path.encode() + b"\0")
            digest.update(raw + b"\0")
        return (list(selected.values()),
                {"errors": errors, "aliases": aliases, "files": len(selected),
                 "bytes": total, "loc": sum(_loc(raw) for _, _, raw in selected.values()),
                 "digest": digest.hexdigest() if selected else None,
                 "directory_roles": roles})
    finally:
        if archive is not None:
            archive.close()


def _loc(raw: bytes) -> int:
    return raw.count(b"\n") + (1 if raw and not raw.endswith(b"\n") else 0)


def enumerate_selection(source) -> list[dict]:
    """Selected production files with language, byte size, sha256 and logical LOC."""
    files, _scope = source_files(source)
    rows = []
    for path, language, raw in sorted(files):
        rows.append({"path": path, "language": language, "bytes": len(raw),
                     "sha256": hashlib.sha256(raw).hexdigest(), "loc": _loc(raw)})
    return rows


def selected_source_count_and_loc(source) -> tuple[int, int]:
    """``(files, logical_source_lines)`` for the exact v3 selected file set."""
    rows = enumerate_selection(source)
    return len(rows), sum(row["loc"] for row in rows)


def selected_source_digest(source) -> tuple[str | None, int, int]:
    """``(sha256, files, logical_loc)`` for the exact v3 selected file set.

    The *file set* is the real v3 enumeration, including extensionless shebang
    scripts the v2 filter missed.  For a directory snapshot the digest keeps the
    historical ``os.walk`` ordering (root files before subdirectories) so it
    still matches the frozen projection whenever the file set is unchanged; only
    a genuine file-set difference (e.g. a missed shebang script) changes it.
    """
    source = Path(source)
    files, scope = source_files(source)
    by_path = {path: raw for path, _language, raw in files}
    if source.is_dir():
        ordered: list[tuple[str, bytes]] = []
        for current, dirs, names in os.walk(source, followlinks=False):
            dirs[:] = sorted(dirs)
            base = Path(current)
            for name in sorted(names):
                relative = (base / name).relative_to(source).as_posix()
                if relative in by_path:
                    ordered.append((relative, by_path[relative]))
    else:
        ordered = sorted((path, raw) for path, _language, raw in files)
    digest = hashlib.sha256()
    for path, raw in ordered:
        digest.update(path.encode() + b"\0")
        digest.update(raw + b"\0")
    return (digest.hexdigest() if ordered else None, len(ordered), scope["loc"])


def selection_identity() -> dict:
    """Rule/implementation/dependency identity for provenance propagation."""
    names = (
        "selection_publication_v3.py",
        "nrb_all_family_v2.py",
        "nrb.py",
        "repo_burden_study.py",
        "repo_burden_features.py",
        "repo_burden_c_projection.py",
        "measurement_rules_publication_v3.json",
    )
    identity = {
        "version": VERSION,
        "rules_path": str(RULES_PATH),
        "rules_sha256": _sha_file(RULES_PATH),
        "implementations": {name: _sha_file(RULES_PATH.with_name(name)) for name in names},
        "directory_roles": RULES["scope"]["directory_roles"],
    }
    try:
        identity["dependencies"] = scope.dependencies(RULES)
    except Exception as error:  # pragma: no cover - surfaced as provenance, not a crash
        identity["dependencies_error"] = f"{type(error).__name__}: {error}"
    return identity


# The v3 analyzer imports this module for its side effect: the study module's
# selection and rules are rebound to the publication policy.  ``measure_state``
# resolves both names through the module globals, so the v2 files stay intact.
study.RULES = RULES
study.source_files = source_files
