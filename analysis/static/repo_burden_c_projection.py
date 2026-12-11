"""Configured native-C features for the repository burden study.

measure_files(app, selected, familyconfig) returns feature-engine-compatible rows
for C files only. `selected` contains every canonical selected (path, language,
bytes) tuple; the caller materializes these exact bytes beneath `app` first.
`familyconfig` is the existing nrb_c_v2 configuration, unchanged. No code from the
candidate is executed. The frozen native full-inventory AST validates all C and
headers and owns G/unit G. Any native coverage error invalidates every C row:
no partial translation-unit score is presented as a complete result.

Lexical features use libclang's raw full-main-file token range, including inactive
preprocessor branches and macro definitions. Comments are excluded, literals are
atomic, and original byte spellings feed the feature engine's token hash. Every
byte must be covered by a lexer token or whitespace/line-splice/BOM trivia.
Include declarations are read from original preprocessor lines, not expanded AST
names, and nonliteral/include_next targets remain explicitly unresolved.

measure_and_cache(app, selected, familyconfig, cache_dir) caches a complete C
state, never a single file independently of its headers/configuration. Cached
external-header content hashes are revalidated before reuse. The engine identity
is retained for mixed-language aggregation; c_projection_identity separately
binds this module, frozen C implementations, libclang and the engine identity.
"""
from __future__ import annotations

from bisect import bisect_right
from collections import defaultdict
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import tempfile

import repo_burden_features as engine
import nrb_c_v2 as native

VERSION = "repo-burden-configured-native-c-v1"
_ROOT = Path(__file__).resolve().parent
_SPLICE = re.compile(rb"\\\r?\n")
_INCLUDE = re.compile(rb"(?m)^[ \t\f\v]*\#[ \t]*(include|include_next)\b([^\n]*)")
_LITERAL_INCLUDE = re.compile(rb'^[ \t]*(?:"([^"\n]+)"|<([^>\n]+)>)[ \t\r\f\v]*$')


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@lru_cache(maxsize=1)
def projection_identity() -> str:
    implementations = [Path(__file__), _ROOT / "nrb_c_v2.py", Path(native.frozen.__file__)]
    return _digest({"version": VERSION, "engine": engine.analyzer_identity(),
                    "implementations": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                        for p in implementations},
                    "runtime": native.frozen.runtime_identity()})


def _selected(app, selected):
    """Reject path/materialization mismatches rather than measure different bytes."""
    app = Path(app).resolve()
    result, seen = [], set()
    for path, language, source in sorted(selected, key=lambda item: item[0]):
        if (not path or posixpath.isabs(path) or posixpath.normpath(path) != path
                or path == ".." or path.startswith("../") or path in seen):
            raise ValueError("selected paths must be unique canonical repository-relative names")
        seen.add(path)
        target = app / path
        if not target.resolve().is_relative_to(app) or target.is_symlink():
            raise ValueError("selected source path escapes materialized application or is a symlink")
        if target.read_bytes() != source:
            raise ValueError("materialized source differs from selected bytes: " + path)
        result.append((path, language, source))
    return app, result


def _state_identity(selected, config):
    return _digest({"projection": projection_identity(), "config": config,
                    "selected": [[p, language, hashlib.sha256(source).hexdigest()]
                                 for p, language, source in selected]})


def _empty_row(path, source, state_identity, config_identity):
    sha = hashlib.sha256(source).hexdigest()
    identity = engine.analyzer_identity()
    return {"path": path, "language": "c", "sha256": sha,
            "source_bytes": len(source), "analyzer_identity": identity,
            "c_projection_identity": projection_identity(),
            "c_configuration_identity": config_identity,
            "c_state_identity": state_identity,
            "cache_key": _digest([identity, projection_identity(), state_identity, path, sha]),
            "control_projection": VERSION, "token_identity": "blake2b-128-exact-spelling-v1",
            "token_count": None, "tokens": [], "G": None, "unit_G": [], "units": [],
            "dependencies": [], "complete": False, "errors": [], "adaptations": []}


def _compiler_args(app, paths, config, header):
    project_dirs = sorted({str((app / path).parent) for path in paths})
    return ["-x", "c-header" if header else "c", "-std=" + config["standard"], "-nostdinc",
            *["-D" + definition for definition in config["defines"]],
            *[item for directory in project_dirs for item in ("-I", directory)],
            *[item for directory in config["external_includes"]
              for item in ("-I", str(Path(directory).resolve()))]]


def _trivia(value, at_start=False):
    if at_start and value.startswith(b"\xef\xbb\xbf"):
        value = value[3:]
    return not _SPLICE.sub(b"", value).strip(b" \t\r\n\f\v")


def _lex(index, app, path, source, paths, config):
    """No syntax conclusion is drawn from this lexical-only translation unit."""
    cx = native.frozen.cx
    tu = index.parse(str(app / path), args=_compiler_args(
        app, paths, config, Path(path).suffix.lower() != ".c"),
        options=cx.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD)
    file = tu.get_file(str(app / path))
    if file is None:
        raise ValueError("libclang has no main-file lexical source coverage")
    start = cx.SourceLocation.from_offset(tu, file, 0)
    end = cx.SourceLocation.from_offset(tu, file, len(source))
    extent = cx.SourceRange.from_locations(start, end)
    tokens, comments, cursor, count = [], [], 0, 0
    for token in tu.get_tokens(extent=extent):
        a, b = token.extent.start.offset, token.extent.end.offset
        if (token.extent.start.file is None or token.extent.end.file is None
                or Path(token.extent.start.file.name).resolve() != app / path
                or Path(token.extent.end.file.name).resolve() != app / path
                or a < cursor or b <= a or b > len(source)):
            raise ValueError("libclang raw token extent is outside/overlapping main-file bytes")
        if not _trivia(source[cursor:a], at_start=cursor == 0):
            raise ValueError("libclang raw lexer leaves uncovered nontrivia bytes at offset " + str(cursor))
        if token.kind == cx.TokenKind.COMMENT:
            comments.append((a, b))
        else:
            tokens.append(engine._token(source[a:b]))
        cursor, count = b, count + 1
    if not _trivia(source[cursor:], at_start=cursor == 0):
        raise ValueError("libclang raw lexer leaves uncovered trailing nontrivia bytes at offset " + str(cursor))
    return tokens, _includes(source, comments), {
        "kind": "libclang-full-main-file-raw-token-range",
        "covered_source_bytes": len(source), "raw_tokens_including_comments": count,
        "excluded_comments": len(comments), "inactive_preprocessor_tokens": "included"}


def _includes(source, comments):
    masked = bytearray(source)
    for a, b in comments:
        masked[a:b] = bytes(10 if byte == 10 else 32 for byte in source[a:b])
    if masked.startswith(b"\xef\xbb\xbf"):
        masked[:3] = b"   "
    # Preprocessing removes line splices even inside directive names/header
    # operands. Keep a piecewise offset map, not one Python integer per byte.
    chunks, starts, origins, cursor, length = [], [], [], 0, 0
    for splice in _SPLICE.finditer(source):
        starts.append(length)
        origins.append(cursor)
        chunks.append(masked[cursor:splice.start()])
        length += splice.start() - cursor
        cursor = splice.end()
    starts.append(length)
    origins.append(cursor)
    chunks.append(masked[cursor:])
    logical = b"".join(chunks)

    def original(offset):
        segment = bisect_right(starts, offset) - 1
        return origins[segment] + offset - starts[segment]

    lines = [0] + [i + 1 for i, value in enumerate(source) if value == 10]
    result = []
    for match in _INCLUDE.finditer(logical):
        directive = match.group(1).decode("ascii")
        literal = _LITERAL_INCLUDE.fullmatch(match.group(2))
        target = None
        system = False
        if literal is not None:
            raw = literal.group(1) if literal.group(1) is not None else literal.group(2)
            target = raw.decode("utf-8")
            system = literal.group(2) is not None
        item = {"kind": "c-include", "target": target if directive == "include" else None,
                "system": system, "directive": directive,
                "line": bisect_right(lines, original(match.start())),
                "start_byte": original(match.start()), "end_byte": original(match.end())}
        if directive == "include_next":
            item["literal_target"] = target
        if item["target"] is None:
            item["unresolved_reason"] = "include-next-search" if directive == "include_next" else "nonliteral-include-operand"
            item["operand"] = bytes(match.group(2)).strip().decode("utf-8")
        result.append(item)
    return result


def _measure(app, selected, familyconfig):
    cfiles = [(path, source) for path, language, source in selected if language == "c"]
    if not cfiles:
        return [], {}
    state_identity = _state_identity(selected, familyconfig)
    config_identity = _digest(familyconfig)
    rows = [_empty_row(path, source, state_identity, config_identity) for path, source in cfiles]
    paths = [path for path, _ in cfiles]
    cx = native.frozen.cx
    try:
        report = native.measure(app, paths, familyconfig)
    except (OSError, ValueError, RuntimeError, cx.TranslationUnitLoadError) as error:
        for row in rows:
            row["errors"] = [{"kind": type(error).__name__, "message": str(error).replace(str(app), "{state}")}]
        return rows, {}
    external_headers = report.get("external_headers", {})
    if report["status"] != "pass" or not report["coverage"]["complete"]:
        errors = report["errors"] or [{"kind": "native-c-coverage-incomplete"}]
        for row in rows:
            row["errors"] = errors
        return rows, external_headers
    owned = defaultdict(list)
    seen = set()
    for unit in report["units"]:
        key = (unit["path"], unit["start_byte"], unit["end_byte"], unit["name"])
        if key in seen:
            raise ValueError("native C report returned duplicate function ownership")
        seen.add(key)
        owned[unit["path"]].append(unit)
    file_reports = {item["path"]: item for item in report["files"]}
    index = cx.Index.create()
    for row, (path, source) in zip(rows, cfiles):
        try:
            if file_reports.get(path, {}).get("status") != "pass":
                raise ValueError("native C report has no complete selected-file coverage")
            if file_reports[path]["sha256"] != row["sha256"]:
                raise ValueError("native C source bytes changed during measurement")
            tokens, declarations, lexical = _lex(index, app, path, source, paths, familyconfig)
            units = [{k: unit[k] for k in ("name", "kind", "line", "end_line", "start_byte", "end_byte", "G")
                      if k in unit} for unit in owned[path]]
            row.update(tokens=tokens, token_count=len(tokens), units=units,
                       unit_G=[unit["G"] for unit in units], G=sum(unit["G"] for unit in units),
                       dependencies=declarations, complete=True, lexical_coverage=lexical,
                       native_coverage={"kind": file_reports[path]["coverage"],
                                        "translation_units": file_reports[path]["translation_units"]},
                       adaptations=[item for item in report["adaptations"] if item["path"] == path])
        except (OSError, UnicodeError, ValueError, RuntimeError, cx.TranslationUnitLoadError) as error:
            row["errors"] = [{"kind": type(error).__name__, "message": str(error).replace(str(app), "{state}")}]
    return rows, external_headers


def measure_files(app: Path, selected: list[tuple[str, str, bytes]], familyconfig: dict) -> list[dict]:
    """Measure C-only rows; native configuration and all selected bytes are required."""
    app, selected = _selected(app, selected)
    rows, _ = _measure(app, selected, familyconfig)
    return rows


def _external_unchanged(headers, config):
    for label, expected in headers.items():
        match = re.fullmatch(r"\{include:(\d+)\}/(.+)", label)
        if match is None:
            return False
        number, relative = int(match.group(1)), match.group(2)
        if number >= len(config["external_includes"]):
            return False
        root = Path(config["external_includes"][number]).resolve()
        path = (root / relative).resolve()
        if not path.is_relative_to(root):
            return False
        try:
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                return False
        except OSError:
            return False
    return True


def measure_and_cache(app: Path, selected: list[tuple[str, str, bytes]], familyconfig: dict,
                      cache_dir: Path) -> list[dict]:
    """Return cached complete state rows, revalidating external header bytes.

    Cache lookup is bound to all selected bytes, native config, implementation and
    runtime identities. Incomplete results are never persisted. Cache writes are
    atomic and may be duplicated safely by concurrent independent state workers.
    """
    app, selected = _selected(app, selected)
    if not any(language == "c" for _, language, _ in selected):
        return []
    key = _state_identity(selected, familyconfig)
    cache_dir = Path(cache_dir)
    destination = cache_dir / (key + ".json")
    if destination.is_file():
        cached = json.loads(destination.read_text())
        if (cached["state_identity"] == key and _external_unchanged(cached["external_headers"], familyconfig)):
            return cached["rows"]
    rows, external_headers = _measure(app, selected, familyconfig)
    if all(row["complete"] for row in rows):
        cache_dir.mkdir(parents=True, exist_ok=True)
        payload = {"version": VERSION, "state_identity": key,
                   "external_headers": external_headers, "rows": rows}
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=cache_dir,
                                             prefix=key + ".", suffix=".tmp", delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(payload, stream, sort_keys=True, separators=(",", ":"))
            os.replace(temporary, destination)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    return rows
