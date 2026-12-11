"""Immutable formatting configuration values."""
from dataclasses import dataclass
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
import fnmatch
import glob as _glob
import json
import os
import tomllib

_STAGE = 41

_BOOL = {"true": True, "yes": True, "on": True, "1": True,
         "false": False, "no": False, "off": False, "0": False}
_WRAP_MODES = {"GRID": 0, "VERTICAL": 1, "HANGING_INDENT": 2,
               "VERTICAL_HANGING_INDENT": 3, "NOQA": 4}
_PROFILES = {
    "default": {},
    "black": {"line_length": 88, "multi_line_output": "VERTICAL_HANGING_INDENT"},
    "google": {"line_length": 88, "force_single_line": True},
    "compact": {"line_length": 88, "force_single_line": True},
}
_FILENAMES = ("pyproject.toml", "isort.json")


def _defaults():
    values = {"line_length": 79}
    if _STAGE >= 2:
        values["profile"] = "default"
    if _STAGE >= 5:
        values["wrap_length"] = 0
    if _STAGE >= 6:
        values["force_single_line"] = False
    if _STAGE >= 13:
        values["skip"] = ()
    if _STAGE >= 31:
        values["multi_line_output"] = "grid"
    if _STAGE >= 36:
        values["src_paths"] = ()
    if _STAGE >= 41:
        values["skip_glob"] = ()
        values["include_glob"] = ()
    return values


def _as_tuple(value):
    if isinstance(value, str):
        parts = value.replace("\n", ",").split(",")
        return tuple(part.strip() for part in parts if part.strip())
    return tuple(value)


def _expand_src_paths(entries):
    result = []
    for entry in entries:
        text = os.path.expanduser(str(entry)) if _STAGE >= 36 else str(entry)
        glob_chars = ("*",) if _STAGE < 38 else ("*", "?", "[")
        if _STAGE >= 37 and any(ch in text for ch in glob_chars):
            matches = sorted((Path(os.path.abspath(item)) for item in _glob.glob(text)),
                             key=lambda path: path.as_posix())
        elif _STAGE >= 37:
            matches = [Path(os.path.abspath(text))]
        else:
            matches = [Path(text)]
        for match in matches:
            if match not in result:
                result.append(match)
    return tuple(result)


def _portable(value):
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (set, frozenset)):
        return sorted(_portable(item) for item in value)
    if isinstance(value, (list, tuple)):
        return [_portable(item) for item in value]
    if isinstance(value, dict):
        return {key: _portable(item) for key, item in value.items()}
    return value


def _validate(values):
    values = dict(values)
    if _STAGE >= 9:
        unknown = set(values) - set(_defaults())
        if unknown:
            raise ValueError("unknown settings: " + ", ".join(sorted(unknown)))
    if _STAGE >= 4:
        line_length = values.get("line_length", 79)
        if type(line_length) is not int or line_length <= 0:
            raise ValueError("line_length must be a positive integer")
    if _STAGE >= 5:
        wrap_length = values.get("wrap_length", 0)
        if type(wrap_length) is not int or wrap_length < 0:
            raise ValueError("wrap_length must be a non-negative integer")
    if _STAGE >= 6:
        force = values.get("force_single_line", False)
        if type(force) is not bool:
            raise ValueError("force_single_line must be a boolean")
    if _STAGE >= 30 and "skip" in values:
        values["skip"] = _as_tuple(values["skip"])
    if _STAGE >= 31 and "multi_line_output" in values:
        mode = values["multi_line_output"]
        if isinstance(mode, str):
            key = mode.strip().upper()
            if key in _WRAP_MODES:
                values["multi_line_output"] = _WRAP_MODES[key]
            elif key.isdigit():
                values["multi_line_output"] = int(key)
            else:
                raise ValueError("unknown multi_line_output: " + mode)
        elif type(mode) is not int:
            raise ValueError("multi_line_output must be a name or integer")
    if _STAGE >= 36 and "src_paths" in values:
        values["src_paths"] = _expand_src_paths(_as_tuple(values["src_paths"]))
    if _STAGE >= 41:
        for name in ("skip_glob", "include_glob"):
            if name in values:
                values[name] = _as_tuple(values[name])
    return values


@dataclass(frozen=True)
class Config:
    values: object
    provenance: object
    config_file: str | None = None

    def __post_init__(self):
        if _STAGE >= 10:
            object.__setattr__(self, "values", MappingProxyType(dict(self.values)))
        if _STAGE >= 11:
            object.__setattr__(self, "provenance", MappingProxyType(dict(self.provenance)))

    def __getattr__(self, name):
        try:
            return self.values[name]
        except KeyError as error:
            raise AttributeError(name) from error

    if _STAGE >= 12:
        def to_dict(self):
            result = dict(self.values)
            if _STAGE >= 13:
                result = {key: _portable(value) for key, value in result.items()}
            return result

    if _STAGE >= 14:
        @classmethod
        def from_mapping(cls, mapping):
            values = _validate(mapping)
            return cls(values, {key: "explicit" for key in values})

        def to_snapshot(self):
            return {"values": self.to_dict(), "provenance": dict(self.provenance),
                    "config_file": self.config_file}

        @classmethod
        def from_snapshot(cls, snapshot):
            if not isinstance(snapshot, Mapping):
                raise TypeError("snapshot must be a mapping")
            if set(snapshot) != {"values", "provenance", "config_file"}:
                raise ValueError("snapshot must have values, provenance and config_file")
            values, provenance = snapshot["values"], snapshot["provenance"]
            config_file = snapshot["config_file"]
            if not isinstance(values, Mapping) or not isinstance(provenance, Mapping):
                raise ValueError("snapshot values and provenance must be mappings")
            values = _validate(values)
            if set(provenance) != set(values):
                raise ValueError("provenance keys must match value keys")
            if not all(isinstance(label, str) for label in provenance.values()):
                raise ValueError("provenance labels must be strings")
            if config_file is not None and not isinstance(config_file, str):
                raise ValueError("config_file must be a string or None")
            return cls(values, dict(provenance), config_file)

    if _STAGE >= 15:
        def with_overrides(self, **values):
            merged = {**self.values, **values}
            if _STAGE >= 16:
                merged = _validate(merged)
            return Config(merged, {**self.provenance, **{key: "explicit" for key in values}})

    if _STAGE >= 17:
        def differences(self, other):
            if _STAGE >= 18 and not isinstance(other, Config):
                raise TypeError("other must be a Config")
            left, right = self.to_dict(), other.to_dict()
            return {key: (value, right[key]) for key, value in left.items() if value != right[key]}


def _read_file(path):
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    if _STAGE >= 20 and path.suffix == ".json":
        data = json.loads(text)
        if _STAGE >= 21 and not isinstance(data, dict):
            raise ValueError("JSON configuration must be an object")
        return data
    if path.suffix == ".toml" or path.name == "pyproject.toml":
        data = tomllib.loads(text)
        return data.get("tool", {}).get("isort", data)
    raise ValueError("unsupported configuration file: " + str(path))


def load_config(*, defaults=None, file_values=None, env=None, explicit=None,
                config_file=None, settings_file=None, settings_path=None,
                settings_files=(), config_search_depth=None, source_label=None):
    values = _defaults()
    provenance = {key: "default" for key in values} if _STAGE >= 8 else {}
    layers = [("defaults", dict(defaults or {}))]
    if _STAGE >= 40:
        profile = values.get("profile", "default")
        for layer in (defaults or {}, file_values or {}, env or {}, explicit or {}):
            if "profile" in layer:
                profile = layer["profile"]
        if isinstance(profile, str) and "," in profile:
            for part in profile.split(","):
                name = part.strip()
                if name not in _PROFILES:
                    raise ValueError("unknown profile: " + name)
                layers.append((name + " profile", dict(_PROFILES[name])))
    if _STAGE >= 23 and settings_files:
        if _STAGE >= 24 and (settings_file or settings_path):
            raise ValueError("settings_files cannot be combined with another settings location")
        for location in settings_files:
            layers.append((str(location), _read_file(location)))
    if _STAGE >= 7:
        layers.append((source_label or "file", dict(file_values or {})))
        layers.append(("environment", dict(env or {})))
    if _STAGE >= 3:
        layers.append(("explicit", dict(explicit or {})))
    merged = dict(values)
    for label, layer in layers:
        merged.update(layer)
        if _STAGE >= 8:
            provenance.update({key: label for key in layer})
    merged = _validate(merged)
    return Config(merged, provenance, str(config_file) if config_file is not None else None)


if _STAGE >= 19:
    def load_config_file(path):
        path = Path(os.path.expanduser(str(path))) if _STAGE >= 35 else Path(path)
        data = _read_file(path)
        if _STAGE >= 22:
            return load_config(file_values=data, config_file=str(path), source_label=str(path))
        return load_config(file_values=data, config_file=str(path))


if _STAGE >= 32:
    def discover_config(directory, *, depth=1):
        if _STAGE >= 34 and (type(depth) is not int or depth <= 0):
            raise ValueError("depth must be a positive integer")
        current = Path(os.path.expanduser(str(directory))) if _STAGE >= 35 else Path(directory)
        for _ in range(depth if _STAGE >= 33 else 1):
            for name in _FILENAMES:
                candidate = current / name
                if candidate.is_file():
                    return load_config_file(candidate)
            current = current.parent
        return None


if _STAGE >= 39:
    def expand_profile(name):
        try:
            return dict(_PROFILES[name])
        except KeyError:
            raise ValueError("unknown profile: " + str(name)) from None


if _STAGE >= 25:
    def from_env(prefix="ISORT_", environ=None, **kwargs):
        if _STAGE < 26 and kwargs:
            unexpected = ", ".join(sorted(kwargs))
            raise TypeError("unexpected keyword arguments: " + unexpected)
        if _STAGE >= 28 and environ is None:
            environ = os.environ
        values = {}
        for key, value in (environ or {}).items():
            if not key.startswith(prefix):
                continue
            name = key[len(prefix):].lower()
            if name not in _defaults():
                if _STAGE >= 27:
                    raise ValueError("unknown setting: " + name)
                continue
            if name == "force_single_line" and _STAGE >= 29:
                normalized = value.strip().lower()
                if normalized not in _BOOL:
                    raise ValueError("invalid boolean: " + value)
                value = _BOOL[normalized]
            if name in ("line_length", "wrap_length") and value.strip().lstrip("-").isdigit():
                value = int(value)
            values[name] = value
        return load_config(env=values, explicit=kwargs if _STAGE >= 26 else {})


if _STAGE >= 41:
    def is_skipped(config, path):
        path = Path(path)
        base = Path.cwd()
        try:
            relative = path.resolve().relative_to(base.resolve()).as_posix()
        except ValueError:
            relative = path.as_posix()
        if any(fnmatch.fnmatchcase(relative, pattern) for pattern in config.skip_glob):
            return True
        include = config.include_glob
        if include and path.is_file() and not any(fnmatch.fnmatchcase(relative, pattern) for pattern in include):
            return True
        return False
