"""Behavioral checks for future 1: None means the source did not supply the setting."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.getcwd())


def expect(exc, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except exc:
        return
    except Exception as error:
        raise AssertionError(
            "expected %s, got %s: %s" % (exc.__name__, type(error).__name__, error))
    raise AssertionError("expected %s, call returned normally" % exc.__name__)


def main():
    from isortconfig import Config, discover_config, from_env, load_config, load_config_file

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)

        # --- load_config: a None in a layer is the same as an absent key --------
        config = load_config(file_values={"line_length": 90, "wrap_length": 4},
                             explicit={"line_length": None, "wrap_length": 3})
        assert config.line_length == 90 and config.provenance["line_length"] == "file"
        assert config.wrap_length == 3 and config.provenance["wrap_length"] == "explicit"
        plain = load_config(file_values={"line_length": 90, "wrap_length": 4},
                            explicit={"wrap_length": 3})
        assert config.to_dict() == plain.to_dict()
        assert dict(config.provenance) == dict(plain.provenance)

        top = load_config(file_values={"line_length": None, "force_single_line": None},
                          explicit={"wrap_length": None, "skip": None})
        assert top.to_dict() == load_config().to_dict()
        assert dict(top.provenance) == dict(load_config().provenance)
        assert top.line_length == 79 and top.provenance["line_length"] == "default"
        assert top.provenance["force_single_line"] == "default"
        assert top.provenance["wrap_length"] == "default"

        only_explicit = load_config(explicit={"line_length": None})
        assert only_explicit.line_length == 79
        assert only_explicit.provenance["line_length"] == "default"

        # Falsy real values are values, not unset markers.
        falsy = load_config(file_values={"wrap_length": 4, "force_single_line": True,
                                         "skip": ("a",)},
                            explicit={"wrap_length": 0, "force_single_line": False, "skip": ()})
        assert falsy.wrap_length == 0 and falsy.provenance["wrap_length"] == "explicit"
        assert falsy.force_single_line is False
        assert falsy.provenance["force_single_line"] == "explicit"
        assert falsy.skip == () and falsy.provenance["skip"] == "explicit"

        # Profile composition is decided by the non-None profile of the highest layer.
        composed = load_config(file_values={"profile": "google, compact"},
                               explicit={"profile": None})
        profile_only = load_config(file_values={"profile": "google, compact"})
        assert composed.to_dict() == profile_only.to_dict()
        assert dict(composed.provenance) == dict(profile_only.provenance)
        assert composed.profile == "google, compact"
        assert composed.provenance["profile"] == "file"
        explicit_profile = load_config(explicit={"profile": "google, compact", "wrap_length": None})
        assert explicit_profile.line_length == 88
        assert explicit_profile.to_dict() == load_config(
            explicit={"profile": "google, compact"}).to_dict()
        assert load_config(explicit={"profile": None}).profile == "default"
        assert load_config(file_values={"profile": None}).provenance["profile"] == "default"

        # Validation of the rest of the layer is unchanged.
        expect(ValueError, load_config, explicit={"line_length": None, "wrap_length": -1})
        expect(ValueError, load_config, file_values={"line_length": None, "force_single_line": "yes"})
        expect(ValueError, load_config, explicit={"line_length": 0})

        # --- unknown keys are rejected even when their value is None -----------
        expect(ValueError, load_config, file_values={"nope": None})
        expect(ValueError, load_config, explicit={"nope": None})
        expect(ValueError, load_config, explicit={"line_length": None, "nope": None})
        expect(ValueError, Config.from_mapping, {"nope": None})
        expect(ValueError, Config.from_mapping, {"line_length": None, "nope": None})
        expect(ValueError, load_config().with_overrides, nope=None)
        expect(ValueError, load_config().with_overrides, line_length=None, nope=None)
        expect(ValueError, from_env, environ={}, nope=None)

        # from_mapping behaves exactly as if None-valued keys were absent.
        mapped = Config.from_mapping({"line_length": None, "wrap_length": 3})
        supplied = Config.from_mapping({"wrap_length": 3})
        assert mapped.to_dict() == supplied.to_dict()
        assert dict(mapped.provenance) == dict(supplied.provenance)
        assert mapped.wrap_length == 3 and mapped.provenance["wrap_length"] == "explicit"
        empty = Config.from_mapping({})
        unset = Config.from_mapping({"line_length": None})
        assert unset.to_dict() == empty.to_dict()
        assert dict(unset.provenance) == dict(empty.provenance)
        falsy_mapping = Config.from_mapping({"wrap_length": 0, "skip": None})
        assert falsy_mapping.to_dict() == Config.from_mapping({"wrap_length": 0}).to_dict()
        try:
            mapped.values["line_length"] = 1
        except TypeError:
            pass
        else:
            raise AssertionError("values must stay read-only")

        # --- with_overrides: None leaves value and provenance untouched --------
        base = load_config(file_values={"line_length": 90, "wrap_length": 2})
        same = base.with_overrides(line_length=None)
        assert same is not base and isinstance(same, Config)
        assert same.to_dict() == base.to_dict()
        assert dict(same.provenance) == dict(base.provenance)
        assert same.provenance["line_length"] == "file"
        mixed = base.with_overrides(line_length=None, wrap_length=0, force_single_line=None)
        assert mixed.line_length == 90 and mixed.provenance["line_length"] == "file"
        assert mixed.wrap_length == 0 and mixed.provenance["wrap_length"] == "explicit"
        assert mixed.force_single_line is False
        assert mixed.provenance["force_single_line"] == "default"
        assert base.wrap_length == 2 and base.provenance["wrap_length"] == "file"
        expect(ValueError, base.with_overrides, line_length=None, wrap_length=-1)
        assert base.differences(same) == {}

        # --- from_env keyword settings ------------------------------------------
        env_config = from_env(environ={"ISORT_LINE_LENGTH": "95"}, line_length=None,
                              wrap_length=None)
        assert env_config.line_length == 95
        assert env_config.provenance["line_length"] != "default"
        assert env_config.wrap_length == 0 and env_config.provenance["wrap_length"] == "default"
        env_config = from_env(environ={"ISORT_WRAP_LENGTH": "6"}, line_length=None, skip=("x",))
        assert env_config.wrap_length == 6 and env_config.provenance["wrap_length"] != "default"
        assert env_config.line_length == 79 and env_config.provenance["line_length"] == "default"
        assert env_config.skip == ("x",) and env_config.provenance["skip"] == "explicit"

        # --- JSON null from files: settings_files, load_config_file, discovery ---
        conf = td / "conf.json"
        conf.write_text('{"line_length": null, "wrap_length": 4, "skip": null}', encoding="utf-8")
        loaded = load_config_file(conf)
        assert loaded.line_length == 79 and loaded.provenance["line_length"] == "default"
        assert loaded.wrap_length == 4 and loaded.provenance["wrap_length"] == str(conf)
        assert loaded.skip == () and loaded.provenance["skip"] == "default"
        assert loaded.config_file == str(conf)

        layered = load_config(settings_files=[conf])
        assert layered.line_length == 79 and layered.provenance["line_length"] == "default"
        assert layered.wrap_length == 4 and layered.provenance["wrap_length"] != "default"
        assert layered.skip == () and layered.provenance["skip"] == "default"

        first = td / "first.json"
        first.write_text('{"line_length": 100, "force_single_line": true}', encoding="utf-8")
        second = td / "second.json"
        second.write_text('{"line_length": null, "force_single_line": false, "wrap_length": null}',
                          encoding="utf-8")
        both = load_config(settings_files=[first, second])
        assert both.line_length == 100 and both.force_single_line is False
        assert both.wrap_length == 0 and both.provenance["wrap_length"] == "default"
        assert both.provenance["line_length"] != "default"

        found_dir = td / "found"
        found_dir.mkdir()
        (found_dir / "isort.json").write_text(
            '{"line_length": null, "force_single_line": true, "profile": null}', encoding="utf-8")
        found = discover_config(found_dir)
        assert found.line_length == 79 and found.provenance["line_length"] == "default"
        assert found.force_single_line is True
        assert found.provenance["force_single_line"] == str(found_dir / "isort.json")
        assert found.profile == "default" and found.provenance["profile"] == "default"

        unknown = td / "unknown.json"
        unknown.write_text('{"nope": null}', encoding="utf-8")
        expect(ValueError, load_config_file, unknown)
        expect(ValueError, load_config, settings_files=[unknown])

        # Files without any null are unchanged.
        toml = td / "pyproject.toml"
        toml.write_text("[tool.isort]\nline_length = 91\nwrap_length = 0\n", encoding="utf-8")
        plain = load_config_file(toml)
        assert plain.line_length == 91 and plain.provenance["line_length"] == str(toml)
        assert plain.wrap_length == 0 and plain.provenance["wrap_length"] == str(toml)

    print("future-1 None means unset: ok")


main()
