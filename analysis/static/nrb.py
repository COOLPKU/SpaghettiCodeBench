#!/usr/bin/env python3
"""NRB over a task package's complete selected programming-source inventory.

NRB = candidate control burden / same-family reference executable workload.
Read/parse source only. Functional eligibility is a separate benchmark contract.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import contextmanager
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path, PurePosixPath
import platform
import sys
import tarfile
import tempfile

from python_relationship_graph import analyze_sources

ROOT = Path(__file__).resolve().parents[1]
RULES_PATH = Path(__file__).with_name("nrb_rules.json")
VERSION = "nrb-31family-owned-source-v1"


def load_rules(path=RULES_PATH):
    rules = json.loads(Path(path).read_text())
    if rules["version"] != VERSION:
        raise ValueError("unsupported NRB rules version")
    return rules


def dependencies(rules):
    if sys.version_info[:2] != (3, 12):
        raise ValueError("this NRB epoch requires Python 3.12")
    observed = {name: importlib.metadata.version(name) for name in rules["dependencies"]}
    if observed != rules["dependencies"]:
        raise ValueError(f"NRB parser dependency versions differ: {observed}")
    from nrb_c import runtime_identity
    from nrb_bash import validator_identity
    native_c = runtime_identity()
    if native_c["version"] != rules["c"]["runtime_version"]:
        raise ValueError("native clang differs from the declared measurement dependency")
    return {"python": platform.python_version(), **observed, "native_clang": native_c,
            "bash_validator": validator_identity(rules["bash_validator"])}


def identity(rules):
    names = ["nrb.py", "nrb_c.py", "nrb_bash.py", "nrb_javascript.py", "nrb_treesitter.py",
             "python_relationship_graph.py", "prototype_pattern_cognitive.py",
             "static_source_context.py", "structural_candidates.py"]
    return {"version": VERSION, "rules_sha256": hashlib.sha256(json.dumps(rules, sort_keys=True).encode()).hexdigest(),
            "implementations": {n: hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in names}}


def excluded(relative, rules):
    parts = PurePosixPath(relative).parts
    if any(p in rules["scope"]["exclude_directories"] or p.endswith(".egg-info") for p in parts[:-1]):
        return "nonproduction-environment-or-artifact-directory"
    if parts[-1] in rules["scope"]["exclude_files"]:
        return "test-or-packaging-entrypoint"
    return None


def language_of(relative, head, rules):
    suffix = PurePosixPath(relative).suffix.lower()
    known = rules["scope"]["source_suffixes"].get(suffix)
    if known:
        return known
    if suffix in rules["scope"]["unsupported_source_suffixes"]:
        return "unsupported"
    if head.startswith(b"#!"):
        interpreter = head.splitlines()[0].decode("utf-8", errors="replace").split()
        if any(Path(p).name.startswith("python") for p in interpreter):
            return "python"
        if any(Path(p).name in {"bash", "sh", "dash"} for p in interpreter):
            return "bash"
        if any(Path(p).name in {"node", "nodejs"} for p in interpreter):
            return "javascript"
        return "unsupported"
    return None


@contextmanager
def sources(state, rules):
    """Materialize only selected archive source; never create archive links."""
    state = Path(state).resolve(strict=True)
    inventory = {"included": [], "excluded": [], "assets": [], "errors": []}
    limits = rules["limits"]
    total = 0
    seen = set()

    def admit(relative, size, reader, link=False):
        nonlocal total
        reason = excluded(relative, rules)
        if link and reason is None:
            reason = excluded(relative + "/entry", rules)
        if reason:
            inventory["excluded"].append({"path": relative, "reason": reason})
            return None
        if link:
            inventory["errors"].append({"path": relative, "kind": "production-source-link"})
            return None
        head = reader(512)
        language = language_of(relative, head, rules)
        if language is None:
            inventory["assets"].append({"path": relative, "reason": "non-programming-asset"})
            return None
        if language == "unsupported":
            inventory["errors"].append({"path": relative, "kind": "unsupported-production-language"})
            return None
        if relative in seen:
            raise ValueError(f"duplicate source path: {relative}")
        if size > limits["max_file_bytes"] or total + size > limits["max_total_bytes"]:
            raise ValueError("NRB source byte limit exceeded")
        if len(seen) >= limits["max_files"]:
            raise ValueError("NRB source file limit exceeded")
        data = reader(limits["max_file_bytes"] + 1)
        if len(data) != size:
            raise ValueError(f"source changed or archive size disagrees: {relative}")
        seen.add(relative)
        total += size
        inventory["included"].append({"path": relative, "language": language, "bytes": size,
                                       "sha256": hashlib.sha256(data).hexdigest()})
        return data

    if state.is_dir():
        for directory, dirs, files in os.walk(state, followlinks=False):
            kept = []
            for name in sorted(dirs):
                path = Path(directory) / name
                relative = path.relative_to(state).as_posix()
                if excluded(relative + "/entry", rules):
                    inventory["excluded"].append({"path": relative + "/", "reason": "excluded-directory-role"})
                elif path.is_symlink():
                    inventory["errors"].append({"path": relative, "kind": "unscanned-production-directory-link"})
                else:
                    kept.append(name)
            dirs[:] = kept
            for name in sorted(files):
                path = Path(directory) / name
                relative = path.relative_to(state).as_posix()
                if path.is_symlink():
                    admit(relative, 0, lambda n: b"", link=True)
                else:
                    def reader(n, p=path):
                        with p.open("rb") as stream:
                            return stream.read(n)
                    admit(relative, path.stat().st_size, reader)
        yield state, inventory
    elif state.is_file():
        with tempfile.TemporaryDirectory(prefix="spcb-nrb-") as folder:
            materialized = Path(folder) / "app"
            materialized.mkdir()
            with tarfile.open(state, "r:*") as archive:
                for member in archive:
                    raw = PurePosixPath(member.name)
                    if raw.is_absolute() or ".." in raw.parts:
                        raise ValueError("archive member escapes source root")
                    relative = raw.as_posix()
                    if relative == ".":
                        continue
                    if member.isdir():
                        continue
                    if member.issym() or member.islnk():
                        admit(relative, 0, lambda n: b"", link=True)
                        continue
                    if not member.isfile():
                        if not excluded(relative, rules):
                            raise ValueError(f"unsupported archive entry: {relative}")
                        continue
                    def reader(n, m=member):
                        with archive.extractfile(m) as stream:
                            return stream.read(n)
                    data = admit(relative, member.size, reader)
                    if data is not None:
                        target = materialized / relative
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with target.open("xb") as stream:
                            stream.write(data)
            yield materialized, inventory
    else:
        raise ValueError("state is neither a source directory nor an archive")


def python_layer(state, paths):
    errors = []
    for relative in paths:
        try:
            compile((state / relative).read_bytes(), relative, "exec", dont_inherit=True)
        except (SyntaxError, UnicodeError, ValueError) as error:
            errors.append({"path": relative, "kind": "python-compile-error", "message": str(error)})
    graphs, aliases = [], {}
    ordinary = [p for p in paths if p.endswith(".py")]
    if ordinary:
        graphs.append(analyze_sources(state, ordinary, [".", "src"], resolve_relationships=False))
    scripts = [p for p in paths if not p.endswith(".py")]
    if scripts:
        # The existing Python projection requires .py names. Only filenames,
        # never source bytes, are projected; report original paths and aliases.
        with tempfile.TemporaryDirectory(prefix="nrb-python-scripts-") as folder:
            projected = Path(folder)
            for number, relative in enumerate(scripts):
                alias = f"selected_{number:04d}.py"
                (projected / alias).write_bytes((state / relative).read_bytes())
                aliases[alias] = relative
            graph = analyze_sources(projected, sorted(aliases), ["."], resolve_relationships=False)
            for unit in graph["nodes"]:
                unit["path"] = aliases[unit["path"]]
            for error in graph["errors"]:
                if error.get("path") in aliases:
                    error["path"] = aliases[error["path"]]
            for error in graph["control_contributions"]["unsupported"]:
                alias, separator, rest = error.get("id", "").partition("::")
                if alias in aliases:
                    error["id"] = aliases[alias] + separator + rest
            graphs.append(graph)
    for graph in graphs:
        errors.extend(graph["errors"])
        errors.extend(graph["control_contributions"]["unsupported"])
    units = [{"path": u["path"], "name": u["qualified_name"], "kind": u["kind"],
              "line": u["line"], "G": u.get("cognitive_value"), "S": u["statement_weight"],
              "contributions": u["contributions"]} for graph in graphs for u in graph["nodes"]]
    complete = bool(graphs) and all(g["control_contributions"]["complete"] for g in graphs) and not errors
    return {"language": "python", "version": "execution-owned-pattern-control-v1", "units": units,
            "files": [{"path": p} for p in paths], "errors": errors, "source_aliases": aliases,
            "G": sum(g["control_contributions"]["G"] for g in graphs) if complete else None,
            "S": sum(g["meaningful_statement_count"] for g in graphs) if complete else None,
            "status": "pass" if complete else "inconclusive"}


def snapshot(state, family, rules=None):
    rules = rules if rules is not None else load_rules()
    report = {"input": str(Path(state).resolve()), "family": family, "status": "inconclusive",
              "G": None, "S": None, "source_tree_sha256": None, "scope": {}, "layers": {},
              "adaptations": [], "errors": []}
    try:
        with sources(state, rules) as (app, inventory):
            report["scope"] = inventory
            report["errors"].extend(inventory["errors"])
            digest = hashlib.sha256()
            grouped = defaultdict(list)
            for item in sorted(inventory["included"], key=lambda r: r["path"]):
                digest.update((item["path"] + "\0" + item["sha256"] + "\n").encode())
                grouped[item["language"]].append(item["path"])
            report["source_tree_sha256"] = digest.hexdigest()
            for language, paths in sorted(grouped.items()):
                if language == "python":
                    layer = python_layer(app, paths)
                elif language == "c":
                    from nrb_c import measure as measure_c
                    config = {k: v for k, v in rules["c"].items() if k not in {"family_overrides", "project_includes", "interpretation"}}
                    config.update(rules["c"]["family_overrides"].get(family, {}))
                    layer = measure_c(app, paths, config)
                    layer["compiler_args"] = [a.replace(str(app), "{state}") for a in layer["compiler_args"]]
                else:
                    from nrb_treesitter import measure as measure_syntax
                    limits = {**rules["limits"], "bash_validator": rules["bash_validator"]}
                    layer = measure_syntax(app, paths, language, limits)
                report["layers"][language] = layer
                report["errors"].extend({"language": language, **e} for e in layer["errors"])
                report["adaptations"].extend({"language": language, **a} for a in layer.get("adaptations", []))
            if not grouped:
                report["errors"].append({"kind": "empty-production-programming-inventory"})
            complete = bool(grouped) and not report["errors"] and all(l["status"] == "pass" for l in report["layers"].values())
            if complete:
                report.update(status="pass", G=sum(l["G"] for l in report["layers"].values()),
                              S=sum(l["S"] for l in report["layers"].values()))
    except (OSError, ValueError, RuntimeError, SyntaxError, UnicodeError, RecursionError, tarfile.TarError) as error:
        report["errors"].append({"kind": type(error).__name__, "message": str(error)})
    return report


def compare(candidate, reference):
    complete = candidate["status"] == reference["status"] == "pass" and reference["S"] > 0
    return {"status": "pass" if complete else "inconclusive", "G": candidate["G"],
            "S_reference": reference["S"], "NRB": candidate["G"] / reference["S"] if complete else None,
            "S_candidate": candidate["S"],
            "statement_mass_ratio": candidate["S"] / reference["S"] if complete else None,
            "language_quantities": {k: {"G_candidate": candidate["layers"].get(k, {}).get("G"),
                                        "S_reference": reference["layers"].get(k, {}).get("S")}
                                    for k in sorted(set(candidate["layers"]) | set(reference["layers"]))},
            "reason": None if complete else "incomplete source measurement or nonpositive reference workload"}


def measure(family, state, reference=None, rules_path=RULES_PATH):
    rules = load_rules(rules_path)
    observed = dependencies(rules)
    if reference is None:
        reference = ROOT / "harbor/maintenance_tasks" / (family.removesuffix("-builder") + "-natural") / "environment/app"
    ref = snapshot(reference, family, rules)
    candidate = snapshot(state, family, rules)
    return {"schema_version": "spaghetticodebench.nrb.v1", "metric": identity(rules),
            "dependencies": observed, "family": family, "formula": rules["formula"],
            **compare(candidate, ref), "candidate": candidate, "reference": ref,
            "functional_eligibility": "not asserted by source-only evaluator", "official_quality": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family", required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--rules", type=Path, default=RULES_PATH)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = measure(args.family, args.state, args.reference, args.rules)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("family", "status", "G", "S_reference", "NRB")}))
    return 0 if report["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
