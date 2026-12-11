"""Behavioral checks for future 5: src_paths anchor at the directory of their source."""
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
    from isortconfig import Config, discover_config, load_config, load_config_file

    start = os.getcwd()
    saved_home = os.environ.get("HOME")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td).resolve()
        proj = td / "proj"
        proj2 = td / "proj2"
        other = td / "other"
        elsewhere = td / "elsewhere"
        home = td / "home"
        for path in (proj / "src", proj / "lib" / "b", proj / "lib" / "a", proj / "sub" / "child",
                     proj2 / "pkg2", proj2 / "pkg1", td / "shared", other / "g2", other / "g1",
                     elsewhere, home):
            path.mkdir(parents=True)

        toml = proj / "pyproject.toml"
        toml.write_text('[tool.isort]\nsrc_paths = ["src", "lib/*", "../shared", "~/lib", "src"]\n'
                        'line_length = 90\n', encoding="utf-8")
        js = proj2 / "isort.json"
        js.write_text('{"src_paths": ["extra", "pkg?"]}', encoding="utf-8")
        absolute = td / "absolute"
        absjs = proj2 / "abs.json"
        absjs.write_text('{"src_paths": ["%s", "rel"]}' % absolute, encoding="utf-8")

        toml_expected = (proj / "src", proj / "lib" / "a", proj / "lib" / "b", td / "shared",
                         home / "lib")
        js_expected = (proj2 / "extra", proj2 / "pkg1", proj2 / "pkg2")

        os.environ["HOME"] = str(home)
        try:
            for cwd in (elsewhere, proj, other):
                os.chdir(cwd)
                tag = "cwd=" + cwd.name

                loaded = load_config_file(toml)
                assert loaded.src_paths == toml_expected, (tag, loaded.src_paths)
                assert loaded.provenance["src_paths"] == str(toml), tag
                assert loaded.config_file == str(toml) and loaded.line_length == 90, tag
                assert all(isinstance(item, Path) for item in loaded.src_paths), tag

                loaded = load_config_file(js)
                assert loaded.src_paths == js_expected, (tag, loaded.src_paths)
                assert loaded.provenance["src_paths"] == str(js), tag
                assert load_config_file(absjs).src_paths == (absolute, proj2 / "rel"), tag

                # discover_config anchors at the directory where the file was found.
                found = discover_config(proj / "sub" / "child", depth=3)
                assert found.config_file == str(toml), tag
                assert found.src_paths == toml_expected, (tag, found.src_paths)
                assert discover_config(proj2).src_paths == js_expected, tag
                assert discover_config(proj / "sub" / "child", depth=1) is None, tag

                # settings_files: each against its own directory, later files replace.
                both = load_config(settings_files=[toml, js])
                assert both.src_paths == js_expected, tag
                both = load_config(settings_files=[js, toml])
                assert both.src_paths == toml_expected, tag
                assert both.provenance["src_paths"] != "default", tag
                assert load_config(settings_files=[js], base_dir=other).src_paths == js_expected, tag
                assert load_config(settings_files=[toml], base_dir="~").src_paths == toml_expected, tag

            # --- base_dir for non-file layers -----------------------------------------
            os.chdir(elsewhere)
            entries = ("app", "g*", "./x/../y")
            expected = (other / "app", other / "g1", other / "g2", other / "y")
            for layer, label in (("file_values", "file"), ("explicit", "explicit")):
                for base in (other, str(other)):
                    config = load_config(**{layer: {"src_paths": entries}}, base_dir=base)
                    assert config.src_paths == expected, (layer, config.src_paths)
                    assert config.provenance["src_paths"] == label, layer
                text = load_config(**{layer: {"src_paths": ("app", "g?")}}, base_dir=other)
                assert text.src_paths == (other / "app", other / "g1", other / "g2"), layer
                assert load_config(**{layer: {"src_paths": ("/abs/path",)}},
                                   base_dir=other).src_paths == (Path("/abs/path"),), layer
                assert load_config(**{layer: {"src_paths": ("~/lib",)}},
                                   base_dir=other).src_paths == (home / "lib",), layer
                expect(ValueError, load_config, **{layer: {"nope": 1}}, base_dir=other)
                expect(ValueError, load_config, **{layer: {"line_length": 0}}, base_dir=other)
                for bad in (5, b"x", ["x"], 1.5):
                    expect(TypeError, load_config, **{layer: {"src_paths": ("a",)}}, base_dir=bad)

            # A relative base_dir is relative to the process directory.
            os.chdir(td)
            rel = load_config(explicit={"src_paths": ("g*",)}, base_dir="other")
            assert rel.src_paths == (other / "g1", other / "g2")

            # Without base_dir the process directory stays the anchor (unchanged behaviour).
            os.chdir(other)
            assert load_config(explicit={"src_paths": ("g*", "app")}).src_paths == (
                other / "g1", other / "g2", other / "app")
            os.chdir(elsewhere)
            assert load_config(explicit={"src_paths": ("app",)}).src_paths == (elsewhere / "app",)
            assert Config.from_mapping({"src_paths": ["app"]}).src_paths == (elsewhere / "app",)
            changed = load_config_file(toml).with_overrides(src_paths=("rel",))
            assert changed.src_paths == (elsewhere / "rel",)
            assert changed.provenance["src_paths"] == "explicit"

            # Precedence: an explicit layer replaces the file layer; base_dir only anchors it.
            layered = load_config(settings_files=[toml], explicit={"src_paths": ("x",)},
                                  base_dir=other)
            assert layered.src_paths == (other / "x",)
            assert layered.provenance["src_paths"] == "explicit"
            assert layered.line_length == 90 and layered.provenance["line_length"] != "default"
            untouched = load_config(settings_files=[toml], explicit={"line_length": 70},
                                    base_dir=other)
            assert untouched.src_paths == toml_expected and untouched.line_length == 70

            # --- from_mapping -----------------------------------------------------------
            mapped = Config.from_mapping({"src_paths": ["app", "g*"], "line_length": 88},
                                         base_dir=other)
            assert mapped.src_paths == (other / "app", other / "g1", other / "g2")
            assert mapped.provenance["src_paths"] == "explicit" and mapped.line_length == 88
            assert Config.from_mapping({"src_paths": ["app"]}, base_dir=str(other)).src_paths == (
                other / "app",)
            plain_mapping = Config.from_mapping({"line_length": 5})
            anchored_mapping = Config.from_mapping({"line_length": 5}, base_dir=other)
            assert anchored_mapping.to_dict() == plain_mapping.to_dict()
            assert dict(anchored_mapping.provenance) == dict(plain_mapping.provenance)
            for bad in (5, b"x", ["x"]):
                expect(TypeError, Config.from_mapping, {"src_paths": ["a"]}, base_dir=bad)
            expect(ValueError, Config.from_mapping, {"nope": 1}, base_dir=other)
            expect(ValueError, Config.from_mapping, {"line_length": 0}, base_dir=other)
            assert mapped.to_dict()["src_paths"] == [
                str(other / "app"), str(other / "g1"), str(other / "g2")]
        finally:
            os.chdir(start)
            if saved_home is None:
                os.environ.pop("HOME", None)
            else:
                os.environ["HOME"] = saved_home

    print("future-5 file-relative src_paths: ok")


main()
