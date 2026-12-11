"""Future-5 checks: a registry-level case policy reaches every matching entry point."""

import pytest

FILES = {
    "a.txt": "alpha",
    "B.TXT": "bravo",
    "c.md": "charlie",
    "D.Md": "delta",
    "sub/E.TXT": "echo",
    "sub/f.txt": "foxtrot",
}
EXACT = ("a.txt", "c.md", "sub/f.txt")
FOLDED = ("B.TXT", "D.Md", "a.txt", "c.md", "sub/E.TXT", "sub/f.txt")
TOP_EXACT = ("a.txt", "c.md")
TOP_FOLDED = ("B.TXT", "D.Md", "a.txt", "c.md")


def _setup(root, **options):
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
        calls.append(text)
        return text.upper()

    registry = LanguageRegistry(**options)
    registry.register(LanguageDescriptor("text", "*.txt", text_parser))
    registry.register(LanguageDescriptor("markdown", "*.md", str.title))
    processors = ProcessorRegistry()
    processors.register(ProcessorDescriptor("wrap", lambda model: "[" + model + "]"))
    return Workspace(root, registry, processors), registry, calls


def _language_of(name):
    return "text" if name.lower().endswith(".txt") else "markdown"


def test_default_policy_attribute_and_constructor():
    from langdesk import LanguageRegistry

    assert LanguageRegistry().case_sensitive is None
    assert LanguageRegistry(case_sensitive=None).case_sensitive is None
    assert LanguageRegistry(case_sensitive=True).case_sensitive is True
    registry = LanguageRegistry(case_sensitive=False)
    assert registry.case_sensitive is False
    registry.case_sensitive = True
    assert registry.case_sensitive is True
    registry.case_sensitive = None
    assert registry.case_sensitive is None


@pytest.mark.parametrize("bad", [0, 1, "yes", "", 2.5, [], object()])
def test_invalid_default_policy_is_rejected(bad):
    from langdesk import LanguageRegistry

    with pytest.raises(TypeError):
        LanguageRegistry(case_sensitive=bad)
    registry = LanguageRegistry(case_sensitive=True)
    with pytest.raises(TypeError):
        registry.case_sensitive = bad
    assert registry.case_sensitive is True


@pytest.mark.parametrize("default,expected,top", [(True, EXACT, TOP_EXACT), (False, FOLDED, TOP_FOLDED)])
def test_workspace_listing_loading_and_classification_follow_the_default(
    tmp_path, default, expected, top
):
    workspace, registry, calls = _setup(tmp_path, case_sensitive=default)
    assert workspace.paths() == expected
    assert workspace.paths(case_sensitive=None) == expected
    assert workspace.paths(recursive=False) == top
    assert workspace.paths(recursive=False, case_sensitive=None) == top
    assert workspace.classify() == {path: _language_of(path) for path in expected}
    assert list(workspace.classify(case_sensitive=None)) == list(expected)
    models = workspace.load_all()
    assert list(models) == list(expected)
    assert models["c.md"] == "[Charlie]" and models["a.txt"] == "[ALPHA]"
    assert sorted(calls) == sorted(FILES[p] for p in expected if p.lower().endswith(".txt"))
    for relative in FILES:
        if relative in expected:
            assert workspace.load(relative) is models[relative]
        else:
            from langdesk import RegistrationError

            with pytest.raises(RegistrationError):
                workspace.load(relative)
    assert len(calls) == len([p for p in expected if p.lower().endswith(".txt")])


@pytest.mark.parametrize("default,override,expected", [
    (True, False, FOLDED),
    (False, True, EXACT),
    (None, False, FOLDED),
    (None, True, EXACT),
    (True, True, EXACT),
    (False, False, FOLDED),
])
def test_explicit_per_call_policy_overrides_the_default(tmp_path, default, override, expected):
    workspace, registry, _ = _setup(tmp_path, case_sensitive=default)
    assert workspace.paths(case_sensitive=override) == expected
    assert tuple(workspace.classify(case_sensitive=override)) == expected
    for relative in FILES:
        matched = registry.candidates(relative, case_sensitive=override)
        assert bool(matched) == (relative in expected)
        if matched:
            assert registry.for_filename(relative, case_sensitive=override).name == _language_of(relative)


@pytest.mark.parametrize("default", [True, False])
def test_registry_entry_points_follow_the_default(tmp_path, default):
    from langdesk import RegistrationError

    _, registry, _ = _setup(tmp_path, case_sensitive=default)
    text, markdown = registry.find("text"), registry.find("markdown")
    assert registry.candidates("a.txt") == (text,)
    assert registry.for_filename("c.md") is markdown
    assert registry.for_filename("c.md", preferred="MARKDOWN") is markdown
    if default:
        assert registry.candidates("B.TXT") == ()
        with pytest.raises(RegistrationError):
            registry.for_filename("D.Md")
        with pytest.raises(RegistrationError):
            registry.for_filename("D.Md", preferred="markdown")
    else:
        assert registry.candidates("B.TXT") == (text,)
        assert registry.for_filename("D.Md") is markdown
        assert registry.for_filename("sub/E.TXT", preferred="text") is text
    assert registry.find("TEXT") is text
    assert registry.candidates("B.TXT", case_sensitive=not default) == ((text,) if default else ())


@pytest.mark.parametrize("default", [None, True, False])
def test_invalid_per_call_policy_still_raises_type_error(tmp_path, default):
    workspace, registry, _ = _setup(tmp_path, case_sensitive=default)
    for bad in ("yes", 1, 0, [], 2.0):
        with pytest.raises(TypeError):
            registry.candidates("a.txt", case_sensitive=bad)
        with pytest.raises(TypeError):
            registry.for_filename("a.txt", case_sensitive=bad)
        with pytest.raises(TypeError):
            workspace.paths(case_sensitive=bad)
        with pytest.raises(TypeError):
            workspace.classify(case_sensitive=bad)


def test_changing_the_default_revalidates_loads_without_touching_the_cache(tmp_path):
    from langdesk import RegistrationError

    workspace, registry, calls = _setup(tmp_path, case_sensitive=False)
    first = workspace.load("B.TXT")
    assert first == "[BRAVO]" and calls == ["bravo"]
    descriptors = registry.descriptors()

    registry.case_sensitive = True
    with pytest.raises(RegistrationError):
        workspace.load("B.TXT")
    assert workspace.paths() == EXACT
    assert registry.descriptors() == descriptors
    assert registry.find("TEXT") is descriptors[0]

    registry.case_sensitive = False
    assert workspace.load("B.TXT") is first
    assert calls == ["bravo"]
    assert workspace.invalidate("B.TXT") == 1

    registry.case_sensitive = True
    assert workspace.invalidate("B.TXT") == 0
    assert workspace.classify() == {path: _language_of(path) for path in EXACT}
    registry.case_sensitive = None
    assert workspace.paths(case_sensitive=False) == FOLDED
    assert workspace.paths(case_sensitive=True) == EXACT


def test_registry_without_the_option_keeps_published_behavior(tmp_path):
    workspace, registry, calls = _setup(tmp_path)
    assert registry.case_sensitive is None
    assert workspace.paths(case_sensitive=True) == EXACT
    assert workspace.paths(case_sensitive=False) == FOLDED
    assert tuple(workspace.classify(case_sensitive=False)) == FOLDED
    assert workspace.paths(recursive=False, case_sensitive=False) == TOP_FOLDED
    assert workspace.load("a.txt") == "[ALPHA]"
    assert workspace.load("a.txt") == "[ALPHA]"
    assert calls == ["alpha"]
    assert registry.candidates("A.TXT", case_sensitive=False) == (registry.find("text"),)
    assert registry.candidates("A.TXT", case_sensitive=True) == ()
