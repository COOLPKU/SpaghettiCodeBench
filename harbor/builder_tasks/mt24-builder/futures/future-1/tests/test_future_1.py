"""Future-1 checks: freezing registries rejects every mutating entry point."""

import pytest


def _language_registry():
    from langdesk import LanguageDescriptor, LanguageRegistry

    calls = []

    def text_parser(text):
        calls.append(text)
        return ["T", text]

    registry = LanguageRegistry()
    text = registry.register(LanguageDescriptor("Text", "*.txt", text_parser, priority=2))
    other = registry.register(LanguageDescriptor("other", "*.oth", str.upper))
    return registry, text, other, calls


def _lang(name, pattern="*.x", parser=str.upper):
    from langdesk import LanguageDescriptor

    return LanguageDescriptor(name, pattern, parser)


def _decorate(registry):
    from langdesk import language

    @language(registry, "decorated", "*.deco")
    def parse(text):
        return text

    return parse


LANGUAGE_MUTATIONS = {
    "register": lambda r: r.register(_lang("brand-new")),
    "register_invalid": lambda r: r.register("not a descriptor"),
    "register_duplicate": lambda r: r.register(_lang("TEXT")),
    "register_all": lambda r: r.register_all([_lang("a1"), _lang("a2")]),
    "register_all_iterator": lambda r: r.register_all(iter([_lang("b1")])),
    "register_all_empty": lambda r: r.register_all([]),
    "unregister_existing": lambda r: r.unregister("TEXT"),
    "unregister_absent": lambda r: r.unregister("absent"),
    "unregister_invalid": lambda r: r.unregister(5),
    "replace_existing": lambda r: r.replace(_lang("text", "*.txt", str.lower)),
    "replace_unknown": lambda r: r.replace(_lang("unknown")),
    "replace_invalid": lambda r: r.replace(None),
    "decorator": _decorate,
}


@pytest.mark.parametrize("name", sorted(LANGUAGE_MUTATIONS))
def test_frozen_language_registry_rejects_every_mutation(name):
    from langdesk import RegistrationError

    registry, text, other, calls = _language_registry()
    first = registry.build("text", "one")
    other_model = registry.build("other", "one")
    before = registry.descriptors()
    assert registry.frozen is False

    assert registry.freeze() is None
    assert registry.frozen is True
    with pytest.raises(RegistrationError):
        LANGUAGE_MUTATIONS[name](registry)

    assert registry.frozen is True
    assert registry.descriptors() == before
    assert all(a is b for a, b in zip(registry.descriptors(), (text, other)))
    assert len(registry) == 2
    assert registry.find("TEXT") is text
    assert registry.find("brand-new") is None and registry.find("decorated") is None
    # the failed call evicted nothing and parsed nothing
    assert registry.build("text", "one") is first
    assert registry.build("OTHER", "one") is other_model
    assert calls == ["one"]
    assert registry.clear_cache("text") == 1


@pytest.mark.parametrize("name", sorted(LANGUAGE_MUTATIONS))
def test_unfreeze_restores_language_mutations(name):
    from langdesk import RegistrationError

    registry, text, other, calls = _language_registry()
    registry.freeze()
    registry.freeze()
    assert registry.frozen is True
    assert registry.unfreeze() is None
    assert registry.unfreeze() is None
    assert registry.frozen is False

    # the published behavior of each call is unchanged once unfrozen
    if name in {"register_invalid", "register_duplicate", "unregister_invalid", "replace_invalid"}:
        with pytest.raises(RegistrationError):
            LANGUAGE_MUTATIONS[name](registry)
        assert registry.descriptors() == (text, other)
    else:
        LANGUAGE_MUTATIONS[name](registry)
    if name == "register":
        assert registry.find("BRAND-NEW") is not None
    if name == "register_all":
        assert [d.name for d in registry.descriptors()] == ["Text", "other", "a1", "a2"]
    if name == "unregister_existing":
        assert registry.find("text") is None
    if name == "replace_existing":
        assert registry.find("text") is not text
    if name == "replace_unknown":
        assert registry.find("unknown") is not None
    if name == "decorator":
        assert registry.find("decorated") is not None


def test_frozen_language_registry_keeps_reads_and_cache_available():
    registry, text, other, calls = _language_registry()
    registry.freeze()
    assert registry.find("text") is text
    assert registry.candidates("a.txt") == (text,)
    assert registry.for_filename("b.oth") is other
    built = registry.build("text", "fresh")
    assert registry.build("TEXT", "fresh") is built
    assert calls == ["fresh"]
    assert registry.build("text", "fresh", refresh=True) is not built
    assert registry.clear_cache("text") == 1
    assert registry.clear_cache() == 0
    assert registry.frozen is True


def _processor_registry():
    from langdesk import ProcessorDescriptor, ProcessorRegistry

    calls = []

    def strip(value):
        calls.append("strip")
        return value.strip()

    def upper(value):
        calls.append("upper")
        return value.upper()

    registry = ProcessorRegistry()
    first = registry.register(ProcessorDescriptor("strip", strip, priority=2))
    second = registry.register(ProcessorDescriptor("Upper", upper, priority=1))
    return registry, first, second, calls


def _proc(name, function=str.lower):
    from langdesk import ProcessorDescriptor

    return ProcessorDescriptor(name, function)


PROCESSOR_MUTATIONS = {
    "register": lambda r: r.register(_proc("brand-new")),
    "register_invalid": lambda r: r.register("nope"),
    "register_duplicate": lambda r: r.register(_proc("STRIP")),
    "register_all": lambda r: r.register_all([_proc("a1"), _proc("a2")]),
    "register_all_empty": lambda r: r.register_all([]),
    "unregister_existing": lambda r: r.unregister("upper"),
    "unregister_absent": lambda r: r.unregister("absent"),
    "unregister_invalid": lambda r: r.unregister(None),
    "replace_existing": lambda r: r.replace(_proc("STRIP")),
    "replace_unknown": lambda r: r.replace(_proc("unknown")),
    "replace_invalid": lambda r: r.replace(_proc("bad", None)),
}


@pytest.mark.parametrize("name", sorted(PROCESSOR_MUTATIONS))
def test_frozen_processor_registry_rejects_every_mutation(name):
    from langdesk import RegistrationError

    registry, first, second, calls = _processor_registry()
    assert registry.frozen is False
    assert registry.freeze() is None
    assert registry.frozen is True
    with pytest.raises(RegistrationError):
        PROCESSOR_MUTATIONS[name](registry)

    assert registry.descriptors() == (first, second)
    assert registry.descriptors()[0] is first and registry.descriptors()[1] is second
    assert registry.ordered() == (first, second)
    assert len(registry) == 2
    assert registry.find("UPPER") is second
    assert calls == []
    assert registry.apply("  mixed  ") == "MIXED"
    assert calls == ["strip", "upper"]
    assert registry.apply("  mixed  ", names=["upper"]) == "  MIXED  "


@pytest.mark.parametrize("name", sorted(PROCESSOR_MUTATIONS))
def test_unfreeze_restores_processor_mutations(name):
    from langdesk import RegistrationError

    registry, first, second, calls = _processor_registry()
    registry.freeze()
    assert registry.unfreeze() is None
    assert registry.frozen is False
    if name in {"register_invalid", "register_duplicate", "unregister_invalid", "replace_invalid"}:
        with pytest.raises(RegistrationError):
            PROCESSOR_MUTATIONS[name](registry)
        assert registry.descriptors() == (first, second)
    else:
        PROCESSOR_MUTATIONS[name](registry)
    if name == "register":
        assert registry.find("brand-new") is not None
    if name == "unregister_existing":
        assert registry.find("upper") is None
    if name == "replace_existing":
        assert registry.find("strip") is not first


def test_freeze_state_is_per_registry_and_workspace_keeps_working(tmp_path):
    from langdesk import (
        LanguageDescriptor,
        LanguageRegistry,
        ProcessorDescriptor,
        ProcessorRegistry,
        RegistrationError,
        Workspace,
    )

    (tmp_path / "a.txt").write_text("  one  ", encoding="utf-8")
    (tmp_path / "b.txt").write_text(" two ", encoding="utf-8")
    (tmp_path / "skip.md").write_text("md", encoding="utf-8")
    languages = LanguageRegistry()
    languages.register(LanguageDescriptor("text", "*.txt", lambda text: text))
    processors = ProcessorRegistry()
    processors.register(ProcessorDescriptor("strip", str.strip))
    workspace = Workspace(tmp_path, languages, processors)
    assert workspace.load("a.txt") == "one"

    languages.freeze()
    assert languages.frozen is True
    assert processors.frozen is False
    processors.register(ProcessorDescriptor("upper", str.upper))
    with pytest.raises(RegistrationError):
        languages.register(LanguageDescriptor("markdown", "*.md", str.upper))
    assert workspace.paths() == ("a.txt", "b.txt")
    assert workspace.load("a.txt") == "one"
    assert workspace.load_all() == {"a.txt": "one", "b.txt": "TWO"}
    assert workspace.classify() == {"a.txt": "text", "b.txt": "text"}
    assert workspace.invalidate("a.txt") == 1
    assert workspace.load("a.txt") == "ONE"

    processors.freeze()
    languages.unfreeze()
    assert languages.frozen is False and processors.frozen is True
    languages.register(LanguageDescriptor("markdown", "*.md", str.upper))
    with pytest.raises(RegistrationError):
        processors.unregister("upper")
    assert workspace.classify()["skip.md"] == "markdown"
    assert workspace.load("skip.md") == "MD"
    assert workspace.load("b.txt") == "TWO"
