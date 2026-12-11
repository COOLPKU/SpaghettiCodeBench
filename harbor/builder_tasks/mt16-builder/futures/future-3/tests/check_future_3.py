"""Behavioral checks for future 3: Config.explain reports contribution history."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.getcwd())

from isortconfig import Config, expand_profile, from_env, load_config


def expect(exc, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except exc:
        return
    except Exception as error:
        raise AssertionError(
            "expected %s, got %s: %s" % (exc.__name__, type(error).__name__, error))
    raise AssertionError("expected %s, call returned normally" % exc.__name__)


with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    config = load_config(file_values={"line_length": 90, "wrap_length": 4},
                         explicit={"line_length": 100})
    assert config.explain("line_length") == ("default", "file", "explicit")
    assert config.explain("wrap_length") == ("default", "file")
    assert config.explain("skip") == ("default",)
    assert config.provenance["line_length"] == "explicit"
    assert config.line_length == 100

    # Profile selection itself records the source that supplied its name.
    black = load_config(explicit={"profile": "black"})
    assert black.explain("profile") == ("default", "explicit")

    profile_labels = tuple(
        load_config(explicit={"profile": name + ", default"}).provenance["line_length"]
        for name in ("google", "compact")
        if "line_length" in expand_profile(name)
    )
    combined = load_config(explicit={"profile": "google, compact"})
    assert combined.explain("line_length") == ("default",) + profile_labels
    assert combined.explain("line_length")[-1] == combined.provenance["line_length"]

    # A profile contributes once for each occurrence, even for equal values.
    repeated = load_config(explicit={"profile": "black, black"})
    black_label = repeated.provenance["line_length"]
    assert repeated.explain("line_length") == ("default", black_label, black_label)

    mixed = load_config(explicit={"profile": "google, compact", "line_length": 100})
    assert mixed.explain("line_length") == ("default",) + profile_labels + ("explicit",)
    assert mixed.line_length == 100

    # Ordered settings files contribute separately before explicit settings.
    first = td / "first.json"
    first.write_text('{"line_length": 90}', encoding="utf-8")
    settings = td / "settings.json"
    settings.write_text('{"line_length": 100}', encoding="utf-8")
    layered = load_config(settings_files=[first, settings], explicit={"line_length": 83})
    assert layered.explain("line_length") == (
        "default", str(first), str(settings), "explicit"), layered.explain("line_length")
    assert layered.line_length == 83

    # with_overrides appends one explicit layer without touching the original.
    changed = config.with_overrides(line_length=77)
    assert changed.explain("line_length") == ("default", "file", "explicit", "explicit")
    assert config.explain("line_length") == ("default", "file", "explicit")
    assert (changed.line_length, config.line_length) == (77, 100)
    assert changed.provenance["line_length"] == "explicit"

    # A configuration built from a mapping starts at the explicit layer.
    assert Config.from_mapping({"line_length": 88}).explain("line_length") == ("explicit",)

    # Environment input uses its existing source label before keyword overrides.
    environment = {"ISORT_LINE_LENGTH": "82"}
    env_only = from_env(environ=environment)
    env_label = env_only.provenance["line_length"]
    assert env_only.explain("line_length") == ("default", env_label)
    env_override = from_env(environ=environment, line_length=83)
    assert env_override.explain("line_length") == ("default", env_label, "explicit")
    assert env_override.line_length == 83

    # Default-only settings and query results remain immutable.
    assert load_config().explain("line_length") == ("default",)
    assert isinstance(config.explain("line_length"), tuple)
    expect(KeyError, config.explain, "nope")

print("future-3 Config.explain: ok")
