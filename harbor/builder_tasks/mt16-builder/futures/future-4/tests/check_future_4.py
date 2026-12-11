"""Behavioral checks for future 4: lossless Config snapshots."""
import copy
import json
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


def readonly(mapping):
    try:
        mapping["line_length"] = 1
    except TypeError:
        return
    raise AssertionError("mapping must be read-only")


def main():
    from isortconfig import Config, discover_config, from_env, load_config, load_config_file

    with tempfile.TemporaryDirectory() as td:
        td = Path(td).resolve()
        for name in ("pkg1", "pkg2"):
            (td / name).mkdir()

        toml = td / "pyproject.toml"
        toml.write_text('[tool.isort]\nline_length = 91\nskip = ["a", "b"]\n'
                        'multi_line_output = "HANGING_INDENT"\nforce_single_line = true\n',
                        encoding="utf-8")
        js = td / "settings.json"
        js.write_text('{"wrap_length": 7, "skip_glob": ["x/*", "y/*"], "include_glob": ["z"]}',
                      encoding="utf-8")
        found_dir = td / "found"
        found_dir.mkdir()
        (found_dir / "isort.json").write_text('{"line_length": 66, "profile": "black"}',
                                              encoding="utf-8")

        layered = load_config(file_values={"line_length": 90, "skip": ["p", "q"],
                                           "force_single_line": True, "wrap_length": 7,
                                           "skip_glob": ["x/*", "y/*"], "include_glob": ["z"]},
                              explicit={"src_paths": (str(td / "pkg*"),),
                                        "multi_line_output": "vertical"})
        composed = load_config(file_values={"wrap_length": 5},
                               explicit={"profile": "google, compact", "skip_glob": ("*.tmp",)})
        cases = {
            "default": load_config(),
            "layered": layered,
            "settings-files": load_config(settings_files=[js]),
            "composed": composed,
            "toml": load_config_file(toml),
            "json": load_config_file(js),
            "discovered": discover_config(found_dir),
            "env": from_env(environ={"ISORT_WRAP_LENGTH": "6", "ISORT_SKIP": "m, n"}, line_length=95),
            "mapping": Config.from_mapping({"line_length": 90, "skip": ["a"],
                                            "src_paths": [str(td / "pkg1")]}),
            "overridden": layered.with_overrides(line_length=77, skip=("k",)),
            "empty-mapping": Config.from_mapping({}),
        }
        assert cases["toml"].config_file == str(toml)
        assert cases["discovered"].config_file == str(found_dir / "isort.json")
        assert cases["layered"].src_paths == (td / "pkg1", td / "pkg2")

        for label, config in cases.items():
            original_values = dict(config.values)
            original_prov = dict(config.provenance)
            snap = config.to_snapshot()
            assert type(snap) is dict and set(snap) == {"values", "provenance", "config_file"}, label
            assert snap["values"] == config.to_dict(), label
            assert type(snap["provenance"]) is dict and snap["provenance"] == original_prov, label
            assert snap["config_file"] == config.config_file, label
            assert config.to_snapshot() is not snap and config.to_snapshot() == snap, label
            wire = json.loads(json.dumps(snap))

            for source_name, data in (("snapshot", snap), ("json", wire)):
                restored = Config.from_snapshot(data)
                tag = label + "/" + source_name
                assert isinstance(restored, Config) and restored is not config, tag
                assert dict(restored.values) == original_values, tag
                assert dict(restored.provenance) == original_prov, tag
                assert restored.config_file == config.config_file, tag
                assert restored.differences(config) == {}, tag
                assert restored.to_dict() == config.to_dict(), tag
                assert restored.to_snapshot() == snap, tag
                for key, value in original_values.items():
                    assert type(restored.values[key]) is type(value), (tag, key)
                readonly(restored.values)
                try:
                    restored.provenance["line_length"] = "x"
                except TypeError:
                    pass
                else:
                    raise AssertionError("provenance must be read-only")
                bumped = restored.with_overrides(wrap_length=9)
                expected = config.with_overrides(wrap_length=9)
                assert dict(bumped.provenance) == dict(expected.provenance), tag
                assert dict(bumped.values) == dict(expected.values), tag
                assert bumped.provenance["wrap_length"] == "explicit", tag
                assert dict(restored.provenance) == original_prov, tag

            # Detached in both directions.
            probe = config.to_snapshot()
            probe["provenance"]["line_length"] = "tampered"
            probe["values"]["wrap_length"] = 99
            for value in probe["values"].values():
                if isinstance(value, list):
                    value.append("zzz")
            assert dict(config.values) == original_values, label
            assert dict(config.provenance) == original_prov, label
            holder = config.to_snapshot()
            restored = Config.from_snapshot(holder)
            holder["provenance"]["line_length"] = "tampered"
            holder["values"]["wrap_length"] = 99
            for value in holder["values"].values():
                if isinstance(value, list):
                    value.append("zzz")
            assert dict(restored.values) == original_values, label
            assert dict(restored.provenance) == original_prov, label

        # Provenance is preserved verbatim, not collapsed to "explicit".
        restored = Config.from_snapshot(cases["layered"].to_snapshot())
        assert restored.provenance["wrap_length"] != "default"
        assert restored.provenance["line_length"] == "file"
        assert restored.provenance["force_single_line"] == "file"
        assert restored.provenance["profile"] == "default"
        restored = Config.from_snapshot(cases["composed"].to_snapshot())
        assert restored.provenance["line_length"] == "compact profile"
        assert restored.line_length == 88
        assert Config.from_snapshot(cases["mapping"].to_snapshot()).to_dict() == \
            cases["mapping"].to_dict()
        assert set(Config.from_snapshot(cases["mapping"].to_snapshot()).provenance) == \
            set(cases["mapping"].provenance)

        # Typed fields are re-normalized.
        restored = Config.from_snapshot(json.loads(json.dumps(cases["layered"].to_snapshot())))
        assert restored.skip == ("p", "q") and isinstance(restored.skip, tuple)
        assert restored.skip_glob == ("x/*", "y/*") and restored.include_glob == ("z",)
        assert restored.src_paths == (td / "pkg1", td / "pkg2")
        assert all(isinstance(item, Path) for item in restored.src_paths)
        assert type(restored.multi_line_output) is int
        assert restored.multi_line_output == cases["layered"].multi_line_output

        # --- errors -----------------------------------------------------------------
        good = cases["layered"].to_snapshot()
        for bad in (None, [], "values", 3, [("values", {})]):
            expect(TypeError, Config.from_snapshot, bad)

        def variant(**changes):
            data = copy.deepcopy(good)
            for key, value in changes.items():
                if value is KeyError:
                    del data[key]
                else:
                    data[key] = value
            return data

        expect(ValueError, Config.from_snapshot, variant(values=KeyError))
        expect(ValueError, Config.from_snapshot, variant(provenance=KeyError))
        expect(ValueError, Config.from_snapshot, variant(config_file=KeyError))
        expect(ValueError, Config.from_snapshot, {})
        expect(ValueError, Config.from_snapshot, {**good, "extra": 1})
        expect(ValueError, Config.from_snapshot, variant(values=[1]))
        expect(ValueError, Config.from_snapshot, variant(provenance=[1]))
        expect(ValueError, Config.from_snapshot, variant(config_file=5))
        expect(ValueError, Config.from_snapshot, variant(config_file=["x"]))

        data = variant()
        del data["provenance"]["skip"]
        expect(ValueError, Config.from_snapshot, data)
        data = variant()
        data["provenance"]["extra_setting"] = "file"
        expect(ValueError, Config.from_snapshot, data)
        data = variant()
        data["provenance"]["skip"] = 3
        expect(ValueError, Config.from_snapshot, data)
        data = variant()
        data["values"]["line_length"] = 0
        expect(ValueError, Config.from_snapshot, data)
        data = variant()
        data["values"]["wrap_length"] = True
        expect(ValueError, Config.from_snapshot, data)
        data = variant()
        data["values"]["nope"] = 1
        data["provenance"]["nope"] = "file"
        expect(ValueError, Config.from_snapshot, data)
        data = variant()
        data["values"]["force_single_line"] = "yes"
        expect(ValueError, Config.from_snapshot, data)
        assert Config.from_snapshot(good).line_length == 90

    print("future-4 Config snapshots: ok")


main()
