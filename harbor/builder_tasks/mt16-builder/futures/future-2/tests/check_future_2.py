"""Behavioral checks for future 2: setting names are canonicalized at every entry point."""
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

    baseline = load_config()
    value_keys = set(baseline.values)
    provenance_keys = set(baseline.provenance)
    export_keys = set(baseline.to_dict())
    spelled = {"Line-Length": 90, " WRAP_LENGTH ": 3, "force-single-line": True}

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)

        # --- every layer of load_config ------------------------------------------
        for layer, label in (("file_values", "file"), ("explicit", "explicit")):
            given = dict(spelled)
            config = load_config(**{layer: given})
            assert given == spelled, "caller mapping was modified"
            assert config.line_length == 90 and config.wrap_length == 3, layer
            assert config.force_single_line is True, layer
            assert set(config.values) == value_keys, layer
            assert set(config.provenance) == provenance_keys, layer
            assert config.provenance["line_length"] == label, layer
            assert config.provenance["wrap_length"] == label, layer
            assert config.provenance["skip"] == "default", layer
            assert set(config.to_dict()) == export_keys, layer
            assert load_config(**{layer: {"line_length": 90, "wrap_length": 3,
                                          "force_single_line": True}}).to_dict() == config.to_dict()
            for key in ("Line-Length", "LINE_length"):
                expect(ValueError, load_config, **{layer: {"line_length": 1, key: 2}})
            expect(ValueError, load_config, **{layer: {"line-lengthh": 1}})
            expect(ValueError, load_config, **{layer: {"nope": 1}})
            expect(ValueError, load_config, **{layer: {1: 2}})
            expect(ValueError, load_config, **{layer: {"Line-Length": 0}})
            expect(ValueError, load_config, **{layer: {"wrap-length": -1}})

        # Precedence is by layer, independent of the spelling.
        mixed = load_config(file_values={"line-length": 90, "wrap-length": 4},
                            explicit={"Line_Length": 100})
        assert mixed.line_length == 100 and mixed.provenance["line_length"] == "explicit"
        assert mixed.wrap_length == 4 and mixed.provenance["wrap_length"] == "file"
        file_only = load_config(file_values={"line-length": 90}, explicit={"WRAP_LENGTH": 5})
        assert file_only.line_length == 90 and file_only.provenance["line_length"] == "file"
        assert file_only.wrap_length == 5 and file_only.provenance["wrap_length"] == "explicit"

        # Profile key spelling does not change composition.
        composed = load_config(explicit={"Profile": "google, compact"})
        canonical_profile = load_config(explicit={"profile": "google, compact"})
        assert composed.line_length == 88
        assert dict(composed.provenance) == dict(canonical_profile.provenance)
        assert composed.provenance["profile"] == "explicit" and composed.profile == "google, compact"
        composed = load_config(file_values={" PROFILE ": "google, compact"})
        canonical_profile = load_config(file_values={"profile": "google, compact"})
        assert dict(composed.provenance) == dict(canonical_profile.provenance)
        assert composed.provenance["profile"] == "file"
        expect(ValueError, load_config, explicit={"Profile": "google, nosuch"})

        # --- settings_files -------------------------------------------------------
        settings = td / "settings.json"
        settings.write_text('{"Line-Length": 85, "SKIP": ["a", "b"]}', encoding="utf-8")
        layered = load_config(settings_files=[settings])
        assert layered.line_length == 85 and layered.provenance["line_length"] != "default"
        assert layered.skip == ("a", "b") and layered.provenance["skip"] != "default"
        assert set(layered.values) == value_keys
        dup = td / "dup.json"
        dup.write_text('{"line_length": 1, "line-length": 2}', encoding="utf-8")
        expect(ValueError, load_config, settings_files=[dup])

        # --- load_config_file (TOML and JSON) and discover_config ------------------
        toml = td / "pyproject.toml"
        toml.write_text('[tool.isort]\nline-length = 91\nforce-single-line = true\n'
                        'Multi-Line-Output = 3\n', encoding="utf-8")
        loaded = load_config_file(toml)
        assert loaded.line_length == 91 and loaded.provenance["line_length"] == str(toml)
        assert loaded.force_single_line is True
        assert loaded.provenance["force_single_line"] == str(toml)
        assert loaded.multi_line_output == 3 and loaded.config_file == str(toml)
        assert set(loaded.values) == value_keys

        js = td / "conf.json"
        js.write_text('{"WRAP-LENGTH": 7, "line_length": 80}', encoding="utf-8")
        loaded = load_config_file(js)
        assert loaded.wrap_length == 7 and loaded.line_length == 80
        assert loaded.provenance["wrap_length"] == str(js)
        assert set(loaded.values) == value_keys

        bad = td / "bad.toml"
        bad.write_text('[tool.isort]\nline_length = 1\nline-length = 2\n', encoding="utf-8")
        expect(ValueError, load_config_file, bad)
        bad_json = td / "bad.json"
        bad_json.write_text('{"nope-key": 1}', encoding="utf-8")
        expect(ValueError, load_config_file, bad_json)

        found_dir = td / "found"
        found_dir.mkdir()
        (found_dir / "isort.json").write_text('{"Line-Length": 66}', encoding="utf-8")
        found = discover_config(found_dir)
        assert found.line_length == 66
        assert found.provenance["line_length"] != "default"
        assert set(found.values) == value_keys

        # --- from_mapping ---------------------------------------------------------
        given = {"Line-Length": 90, "force-single-line": False}
        mapped = Config.from_mapping(given)
        assert given == {"Line-Length": 90, "force-single-line": False}
        canonical_mapping = Config.from_mapping({"line_length": 90, "force_single_line": False})
        assert mapped.to_dict() == canonical_mapping.to_dict()
        assert dict(mapped.values) == dict(canonical_mapping.values)
        assert dict(mapped.provenance) == dict(canonical_mapping.provenance)
        assert mapped.line_length == 90 and mapped.force_single_line is False
        assert mapped.provenance["line_length"] == "explicit"
        assert mapped.provenance["force_single_line"] == "explicit"
        expect(ValueError, Config.from_mapping, {"line_length": 1, "line-length": 2})
        expect(ValueError, Config.from_mapping, {"Nope": 1})
        expect(ValueError, Config.from_mapping, {3: 1})
        expect(ValueError, Config.from_mapping, {"LINE-LENGTH": 0})

        # --- with_overrides ---------------------------------------------------------
        base = load_config(file_values={"line_length": 90})
        changed = base.with_overrides(**{"Line-Length": 70, "wrap-length": 2})
        assert (changed.line_length, changed.wrap_length) == (70, 2)
        assert changed.provenance["line_length"] == "explicit"
        assert changed.provenance["wrap_length"] == "explicit"
        assert set(changed.values) == value_keys and set(changed.provenance) == provenance_keys
        assert base.line_length == 90 and base.provenance["line_length"] == "file"
        assert base.differences(changed) == {"line_length": (90, 70), "wrap_length": (0, 2)}
        expect(ValueError, base.with_overrides, **{"line-length": 1, "LINE_LENGTH": 2})
        expect(ValueError, base.with_overrides, **{"Line-Length-X": 1})
        expect(ValueError, base.with_overrides, **{"Line-Length": 0})

        # --- from_env keyword settings --------------------------------------------------
        env_config = from_env(environ={"ISORT_WRAP_LENGTH": "6"},
                              **{"Line-Length": 95, "force-single-line": True})
        assert env_config.line_length == 95 and env_config.force_single_line is True
        assert env_config.provenance["line_length"] == "explicit"
        assert env_config.wrap_length == 6 and env_config.provenance["wrap_length"] != "default"
        assert set(env_config.values) == value_keys
        expect(ValueError, from_env, environ={}, **{"Nope-Key": 1})
        expect(ValueError, from_env, environ={}, **{"Line-Length": 0})

        # --- differences across spellings ---------------------------------------------------
        left = load_config(explicit={"line-length": 90})
        right = load_config(explicit={"LINE_LENGTH": 88})
        assert left.differences(right) == {"line_length": (90, 88)}

    print("future-2 canonical setting names: ok")


main()
