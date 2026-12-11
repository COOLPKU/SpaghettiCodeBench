"""Versioned all-family NRB measurement; functionality never gates static coverage."""
from __future__ import annotations

from collections import defaultdict
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parent
RUNNER = ROOT.parent / "SpaghettiCodeBench-v4/runner"
sys.path.append(str(RUNNER))
import nrb as original

VERSION = "nrb-all-family-owned-source-v2"
RULES = ROOT / "measurement_rules_all_family_v2.json"


def sha_file(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_rules():
    rules = json.loads(RULES.read_text())
    if rules["version"] != VERSION:
        raise ValueError("unexpected all-family measurement version")
    return rules


def identity(rules=None):
    rules = rules or load_rules()
    names = ("nrb_all_family_v2.py", "nrb_c_v2.py", "nrb_bash_v2.py", "measurement_rules_all_family_v2.json")
    return {"version": VERSION,
            "rules_sha256": hashlib.sha256(json.dumps(rules, sort_keys=True).encode()).hexdigest(),
            "implementations": {name: sha_file(ROOT / name) for name in names},
            "reused_counter_identity": original.identity(json.loads((RUNNER / "nrb_rules.json").read_text()))}


def dependencies(rules=None):
    return original.dependencies(rules or load_rules())


def _relative(name):
    raw = PurePosixPath(name)
    if raw.is_absolute() or ".." in raw.parts:
        raise ValueError("source path escapes snapshot: " + name)
    return raw.as_posix()


def _link_target(name, target, hardlink=False):
    if PurePosixPath(target).is_absolute():
        raise ValueError("source alias points outside snapshot: " + name)
    value = posixpath.normpath(target if hardlink else posixpath.join(posixpath.dirname(name), target))
    if value == ".." or value.startswith("../"):
        raise ValueError("source alias points outside snapshot: " + name)
    return value.removeprefix("./")


@contextmanager
def sources(state, rules):
    """Read regular source bytes and classify link objects without creating/following links."""
    state = Path(state).absolute()
    inventory = {"included": [], "excluded": [], "assets": [], "aliases": [], "errors": []}
    entries = {}
    archive = None
    if state.is_file():
        archive = tarfile.open(state, "r:*")
        try:
            for member in archive.getmembers():
                name = _relative(member.name)
                if name == ".":
                    continue
                if name in entries:
                    raise ValueError("duplicate archive path: " + name)
                if member.isdir():
                    entries[name] = {"kind": "directory"}
                elif member.issym() or member.islnk():
                    entries[name] = {"kind": "link", "target": member.linkname, "hardlink": member.islnk()}
                elif member.isfile():
                    entries[name] = {"kind": "file", "size": member.size, "member": member}
                elif original.excluded(name, rules):
                    entries[name] = {"kind": "excluded-special"}
                else:
                    raise ValueError("unsupported snapshot member: " + name)
        except BaseException:
            archive.close()
            raise
    elif state.is_dir():
        for directory, folders, files in os.walk(state, followlinks=False):
            for name in folders[:]:
                path = Path(directory) / name
                relative = path.relative_to(state).as_posix()
                if path.is_symlink():
                    entries[relative] = {"kind": "link", "target": os.readlink(path), "hardlink": False}
                    folders.remove(name)
                elif original.excluded(relative + "/entry", rules):
                    inventory["excluded"].append({"path": relative + "/", "reason": "excluded-directory-role"})
                    folders.remove(name)
                else:
                    entries[relative] = {"kind": "directory"}
            for name in files:
                path = Path(directory) / name
                relative = path.relative_to(state).as_posix()
                if path.is_symlink():
                    entries[relative] = {"kind": "link", "target": os.readlink(path), "hardlink": False}
                elif path.is_file():
                    entries[relative] = {"kind": "file", "size": path.stat().st_size, "path": path}
                else:
                    raise ValueError("unsupported source object: " + relative)
    else:
        raise ValueError("source snapshot is absent: " + str(state))

    def read_entry(entry, count):
        if archive is not None:
            with archive.extractfile(entry["member"]) as stream:
                return stream.read(count)
        with entry["path"].open("rb") as stream:
            return stream.read(count)

    total = 0
    selected = set()
    owners = {}
    limits = rules["limits"]
    with tempfile.TemporaryDirectory(prefix="spcb-nrb-v2-") as folder:
        app = Path(folder)

        def admit(name, entry, canonical=None):
            nonlocal total
            reason = original.excluded(name, rules)
            if reason:
                inventory["excluded"].append({"path": name, "reason": reason})
                return False
            head = read_entry(entry, 512)
            language = original.language_of(name, head, rules)
            if language is None:
                inventory["assets"].append({"path": name, "reason": "non-programming-asset"})
                return False
            if language == "unsupported":
                inventory["errors"].append({"path": name, "kind": "unsupported-production-language"})
                return False
            if name in selected:
                return True
            size = entry["size"]
            if size > limits["max_file_bytes"] or total + size > limits["max_total_bytes"] or len(selected) >= limits["max_files"]:
                raise ValueError("source inventory byte/file limit exceeded")
            data = read_entry(entry, size + 1)
            if len(data) != size:
                raise ValueError("source changed or archive size mismatch: " + name)
            target = app / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            row = {"path": name, "language": language, "bytes": size, "sha256": hashlib.sha256(data).hexdigest()}
            if canonical is not None:
                row["canonical_source"] = canonical
            inventory["included"].append(row)
            selected.add(name)
            owners[canonical if canonical is not None else name] = name
            total += size
            return True

        try:
            for name, entry in sorted(entries.items()):
                if entry["kind"] == "file":
                    admit(name, entry)
            for name, entry in sorted(entries.items()):
                if entry["kind"] != "link":
                    continue
                reason = original.excluded(name, rules) or original.excluded(name + "/entry", rules)
                if reason:
                    inventory["excluded"].append({"path": name, "reason": reason})
                    continue
                chain, current = [], name
                while current in entries and entries[current]["kind"] == "link":
                    if current in chain:
                        inventory["aliases"].append({"path": name, "target": entry["target"], "resolution": "cycle-no-terminal-source-bytes",
                                                     "chain": chain + [current], "additional_programming_bytes": 0})
                        break
                    chain.append(current)
                    link = entries[current]
                    current = _link_target(current, link["target"], link["hardlink"])
                else:
                    terminal = entries.get(current)
                    if terminal is None:
                        inventory["aliases"].append({"path": name, "target": entry["target"], "resolution": "dangling-no-source-bytes",
                                                     "resolved_path": current, "chain": chain, "additional_programming_bytes": 0})
                    elif terminal["kind"] == "directory":
                        children = [(key, value) for key, value in entries.items() if key.startswith(current + "/") and value["kind"] == "file"]
                        uncovered = [key for key, value in children if key not in selected and original.language_of(key, read_entry(value, 512), rules) not in (None, "unsupported")]
                        if uncovered:
                            inventory["errors"].append({"path": name, "kind": "alias-target-source-outside-selected-scope", "paths": uncovered})
                        inventory["aliases"].append({"path": name, "target": entry["target"], "resolution": "directory-alias-owned-at-target",
                                                     "resolved_path": current, "chain": chain, "additional_programming_bytes": 0})
                    elif terminal["kind"] == "file":
                        owner = owners.get(current, name)
                        if owner == name:
                            admit(name, terminal, canonical=current)
                        inventory["aliases"].append({"path": name, "target": entry["target"], "resolution": "file-alias-owned-once",
                                                     "resolved_path": current, "source_owner": owner, "chain": chain,
                                                     "additional_programming_bytes": terminal["size"] if owner == name and name in selected else 0})
                    else:
                        inventory["errors"].append({"path": name, "kind": "alias-target-is-not-regular-source"})
            inventory["selected_programming_bytes"] = total
            inventory["regular_source_files"] = len(selected)
            inventory["complete"] = not inventory["errors"]
            yield app, inventory
        finally:
            if archive is not None:
                archive.close()


def snapshot(state, family, rules=None):
    rules = rules or load_rules()
    report = {"input": str(Path(state).absolute()), "family": family, "measurement_version": VERSION,
              "status": "inconclusive", "measurement_complete": False, "G": None, "S": None,
              "source_tree_sha256": None, "scope": {}, "layers": {}, "adaptations": [], "errors": []}
    try:
        with sources(state, rules) as (app, inventory):
            report["scope"] = inventory
            report["errors"].extend(inventory["errors"])
            digest = hashlib.sha256()
            grouped = defaultdict(list)
            for row in sorted(inventory["included"], key=lambda r: r["path"]):
                digest.update((row["path"] + "\0" + row["sha256"] + "\n").encode())
                grouped[row["language"]].append(row["path"])
            report["source_tree_sha256"] = digest.hexdigest()
            for language, paths in sorted(grouped.items()):
                if language == "python":
                    layer = original.python_layer(app, paths)
                elif language == "c":
                    from nrb_c_v2 import measure
                    config = {k: v for k, v in rules["c"].items() if k not in {"family_overrides", "project_includes", "interpretation"}}
                    config.update(rules["c"]["family_overrides"].get(family, {}))
                    layer = measure(app, paths, config)
                    layer["compiler_args"] = [value.replace(str(app), "{state}") for value in layer.get("compiler_args", [])]
                elif language == "bash":
                    from nrb_bash_v2 import measure
                    layer = measure(app, paths, {**rules["limits"], "bash_validator": rules["bash_validator"]})
                else:
                    from nrb_treesitter import measure
                    layer = measure(app, paths, language, {**rules["limits"], "bash_validator": rules["bash_validator"]})
                report["layers"][language] = layer
                report["errors"].extend({"language": language, **error} for error in layer["errors"])
                report["adaptations"].extend({"language": language, **adaptation} for adaptation in layer.get("adaptations", []))
            if not grouped:
                report["errors"].append({"kind": "empty-programming-source-inventory"})
            complete = bool(grouped) and inventory["complete"] and not report["errors"] and all(layer["status"] == "pass" for layer in report["layers"].values())
            if complete:
                report.update(status="pass", measurement_complete=True,
                              G=sum(layer["G"] for layer in report["layers"].values()),
                              S=sum(layer["S"] for layer in report["layers"].values()))
    except (OSError, ValueError, RuntimeError, SyntaxError, UnicodeError, RecursionError, tarfile.TarError) as error:
        report["errors"].append({"kind": type(error).__name__, "message": str(error)})
    return report
