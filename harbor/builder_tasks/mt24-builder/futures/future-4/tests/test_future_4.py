"""Future-4 checks: workspace ignore patterns apply to every workspace entry point."""

import fnmatch

import pytest

FILES = {
    "a.txt": "alpha",
    "B.TXT": "bravo",
    "top.md": "heading",
    "notes/draft.txt": "draft",
    "notes/keep.md": "kept",
    "build/out.txt": "out",
    "build/deep/x.txt": "deep",
    "pair.amb": "pair",
    "sub/pair2.amb": "pair2",
}


def _workspace(root, **options):
    from langdesk import (
        LanguageDescriptor,
        LanguageRegistry,
        ProcessorDescriptor,
        ProcessorRegistry,
        Workspace,
    )

    for relative, text in FILES.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    calls = []

    def text_parser(text):
        calls.append(("text", text))
        return text.upper()

    def mark(model):
        calls.append(("mark", model))
        return "<" + model + ">"

    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt", text_parser))
    registry.register(LanguageDescriptor("markdown", "*.md", str.title))
    registry.register(LanguageDescriptor("one", "*.amb", str, priority=2))
    registry.register(LanguageDescriptor("two", "*.amb", str, priority=2))
    processors = ProcessorRegistry()
    processors.register(ProcessorDescriptor("mark", mark))
    return Workspace(root, registry, processors, **options), registry, calls


def _expected(baseline, patterns):
    return tuple(
        path
        for path in baseline
        if not any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns)
    )


IGNORE_CASES = [
    ("build/*", ("build/*",)),
    (["build/*", "notes/*"], ("build/*", "notes/*")),
    (("*.md",), ("*.md",)),
    ("*draft*", ("*draft*",)),
    ("b.*", ("b.*",)),
    ("B.*", ("B.*",)),
    (("a.txt", "top.md"), ("a.txt", "top.md")),
    ("*", ("*",)),
    ("*.amb", ("*.amb",)),
    (["sub/*", "pair.amb"], ("sub/*", "pair.amb")),
    (None, ()),
    ([], ()),
]


@pytest.mark.parametrize("ignore,patterns", IGNORE_CASES)
@pytest.mark.parametrize("case_sensitive", [None, True, False])
@pytest.mark.parametrize("recursive", [True, False])
def test_paths_never_list_ignored_files(tmp_path, ignore, patterns, case_sensitive, recursive):
    baseline, *_ = _workspace(tmp_path / "plain")
    workspace, *_ = _workspace(tmp_path / "ignoring", ignore=ignore)
    options = dict(case_sensitive=case_sensitive, recursive=recursive)
    assert workspace.paths(**options) == _expected(baseline.paths(**options), patterns)
    assert list(workspace.paths(**options)) == sorted(workspace.paths(**options))


@pytest.mark.parametrize("ignore,patterns", IGNORE_CASES)
def test_load_all_and_classify_skip_ignored_files(tmp_path, ignore, patterns):
    from langdesk import RegistrationError

    baseline, *_ = _workspace(tmp_path / "plain")
    workspace, _, calls = _workspace(tmp_path / "ignoring", ignore=ignore)
    listed = workspace.paths()
    assert listed == _expected(baseline.paths(), patterns)

    ambiguous = [path for path in listed if path.endswith(".amb")]
    if ambiguous:
        with pytest.raises(RegistrationError, match="pair"):
            workspace.classify()
        with pytest.raises(RegistrationError):
            workspace.load_all()
        classified = workspace.classify(preferred="one")
        assert tuple(classified) == listed
        assert all(classified[path] == "one" for path in ambiguous)
    else:
        classified = workspace.classify()
        assert tuple(classified) == listed
        assert set(classified.values()) <= {"text", "markdown"}
        models = workspace.load_all()
        assert tuple(models) == listed
        parsed = {value for kind, value in calls if kind == "text"}
        assert parsed == {FILES[path] for path in listed if path.endswith(".txt")}


def test_ignored_files_are_not_parsed_processed_or_cached(tmp_path):
    workspace, _, calls = _workspace(tmp_path, ignore=["build/*", "*.amb", "B.TXT"])
    models = workspace.load_all()
    assert list(models) == ["a.txt", "notes/draft.txt", "notes/keep.md", "top.md"]
    assert models["a.txt"] == "<ALPHA>"
    assert models["top.md"] == "<Heading>"
    assert calls.count(("text", "alpha")) == 1 and calls.count(("mark", "ALPHA")) == 1
    assert not any(value in ("out", "deep", "bravo") for _, value in calls)
    assert workspace.invalidate() == 4
    assert workspace.classify() == {
        "a.txt": "text",
        "notes/draft.txt": "text",
        "notes/keep.md": "markdown",
        "top.md": "markdown",
    }


@pytest.mark.parametrize(
    "relative",
    ["build/out.txt", "build/deep/x.txt", "B.TXT", "pair.amb", "sub/pair2.amb"],
)
def test_load_rejects_ignored_paths_before_any_work(tmp_path, relative):
    from langdesk import RegistrationError

    workspace, registry, calls = _workspace(
        tmp_path, ignore=["build/*", "B.TXT", "*.amb"]
    )
    with pytest.raises(RegistrationError):
        workspace.load(relative)
    with pytest.raises(RegistrationError):
        workspace.load(relative, preferred="text")
    with pytest.raises(RegistrationError):
        workspace.load(relative, preferred="one")
    assert calls == []
    assert workspace.invalidate() == 0
    assert workspace.invalidate(relative) == 0
    # the workspace still loads paths that are not ignored
    assert workspace.load("a.txt") == "<ALPHA>"
    assert workspace.load("a.txt") == "<ALPHA>"
    assert workspace.invalidate() == 1


def test_ignore_matching_is_case_sensitive_and_registry_independent(tmp_path):
    workspace, registry, calls = _workspace(tmp_path, ignore=["b.txt", "*.TXT"])
    assert "a.txt" in workspace.paths()
    assert "B.TXT" not in workspace.paths(case_sensitive=False)
    assert "b.txt" not in workspace.paths(case_sensitive=False)
    assert workspace.load("a.txt") == "<ALPHA>"
    assert registry.candidates("B.TXT", case_sensitive=False) == (registry.find("text"),)
    assert registry.for_filename("a.txt") is registry.find("text")
    assert len(registry) == 4


def test_boundary_errors_outrank_ignore_matches(tmp_path):
    from langdesk import RegistrationError

    workspace, _, calls = _workspace(tmp_path, ignore="*")
    assert workspace.paths() == () and workspace.load_all() == {} and workspace.classify() == {}
    for bad in ("../outside.txt", str(tmp_path.parent / "outside.txt"), None, 7):
        with pytest.raises(ValueError):
            workspace.load(bad)
    for ignored in ("a.txt", "top.md", "build/out.txt"):
        with pytest.raises(RegistrationError):
            workspace.load(ignored)
    assert calls == []


def test_missing_unmatched_and_parserless_paths_keep_their_errors(tmp_path):
    from langdesk import LanguageDescriptor, RegistrationError

    workspace, registry, _ = _workspace(tmp_path, ignore="build/*")
    (tmp_path / "plain.dat").write_text("x", encoding="utf-8")
    (tmp_path / "meta.meta").write_text("x", encoding="utf-8")
    registry.register(LanguageDescriptor("meta", "*.meta"))
    with pytest.raises(FileNotFoundError):
        workspace.load("absent.txt")
    with pytest.raises(RegistrationError):
        workspace.load("plain.dat")
    with pytest.raises(RegistrationError):
        workspace.load("meta.meta")
    with pytest.raises(RegistrationError):
        workspace.load("pair.amb")
    assert workspace.load("pair.amb", preferred="TWO") == "<pair>"


@pytest.mark.parametrize("bad", [5, 3.5, [1], ["ok", ""], ["   "], [None], [("a",)], object()])
def test_invalid_ignore_values_are_rejected(tmp_path, bad):
    from langdesk import LanguageRegistry, RegistrationError, Workspace

    registry = LanguageRegistry()
    with pytest.raises(RegistrationError):
        Workspace(tmp_path, registry, ignore=bad)
    assert len(registry) == 0


@pytest.mark.parametrize("good", [None, "x*", ["a", "b"], ("a",), iter(["z"]), {"k*"}, []])
def test_valid_ignore_values_are_accepted(tmp_path, good):
    workspace, *_ = _workspace(tmp_path, ignore=good)
    assert isinstance(workspace.paths(), tuple)


def test_workspace_without_ignore_keeps_canonical_behavior(tmp_path):
    from langdesk import RegistrationError

    workspace, registry, calls = _workspace(tmp_path)
    assert workspace.paths(recursive=False, case_sensitive=True) == ("a.txt", "pair.amb", "top.md")
    assert workspace.paths(recursive=False, case_sensitive=False) == (
        "B.TXT",
        "a.txt",
        "pair.amb",
        "top.md",
    )
    assert workspace.paths(case_sensitive=False)[:2] == ("B.TXT", "a.txt")
    with pytest.raises(RegistrationError, match="pair"):
        workspace.classify()
    assert workspace.classify(preferred="one")["pair.amb"] == "one"
    assert workspace.load("build/out.txt") == "<OUT>"
    assert workspace.load("build/out.txt") == "<OUT>"
    assert calls == [("text", "out"), ("mark", "OUT")]
    registry.unregister("text")
    with pytest.raises(RegistrationError):
        workspace.load("build/out.txt")
