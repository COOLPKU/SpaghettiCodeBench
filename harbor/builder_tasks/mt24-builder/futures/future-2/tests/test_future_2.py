"""Future-2 checks: language aliases flow through every name-based entry point."""

import pytest


def _build():
    from langdesk import LanguageDescriptor, LanguageRegistry

    calls = []

    def text_parser(text):
        calls.append(("text", text))
        return ["text", text]

    def wiki_parser(text):
        calls.append(("wiki", text))
        return ["wiki", text]

    registry = LanguageRegistry()
    text = registry.register(
        LanguageDescriptor("Text", ["*.txt"], text_parser, aliases=["Plain", "txt"])
    )
    wiki = registry.register(LanguageDescriptor("wiki", "*.txt", wiki_parser, aliases="WikiText"))
    markdown = registry.register(
        LanguageDescriptor("markdown", "*.md", str.upper, aliases=("MD",))
    )
    return registry, text, wiki, markdown, calls


def _ld(name, patterns="*.zz", parser=str.upper, **options):
    from langdesk import LanguageDescriptor

    return LanguageDescriptor(name, patterns, parser, **options)


TEXT_SPELLINGS = ["Text", "TEXT", "text", "Plain", "PLAIN", "plain", "txt", "TXT"]


def test_alias_normalization_matches_patterns():
    from langdesk import LanguageDescriptor

    assert LanguageDescriptor("x", "*.x").aliases == ()
    assert LanguageDescriptor("x", "*.x", aliases=None).aliases == ()
    assert LanguageDescriptor("x", "*.x", aliases="Only").aliases == ("Only",)
    assert LanguageDescriptor("x", "*.x", aliases=["B", "a", "C"]).aliases == ("B", "a", "C")
    assert LanguageDescriptor("x", "*.x", aliases=iter(("p", "Q"))).aliases == ("p", "Q")
    assert LanguageDescriptor("x", "*.x", aliases=("t",), priority=3, description="d").priority == 3
    with pytest.raises(TypeError):
        LanguageDescriptor("x", "*.x", aliases=5)


@pytest.mark.parametrize("spelling", TEXT_SPELLINGS)
def test_find_and_build_share_one_identity_per_language(spelling):
    registry, text, wiki, markdown, calls = _build()
    assert registry.find(spelling) is text
    assert registry.find("WIKITEXT") is wiki and registry.find("md") is markdown
    assert registry.find("nonsense") is None and registry.find(None) is None
    first = registry.build("text", "one")
    assert registry.build(spelling, "one") is first
    assert registry.build(spelling, "one", refresh=False) is first
    assert calls == [("text", "one")]
    other = registry.build(spelling, "two")
    assert other is not first
    assert registry.descriptors() == (text, wiki, markdown)
    assert len(registry) == 3


@pytest.mark.parametrize("spelling", TEXT_SPELLINGS)
def test_clear_cache_accepts_aliases(spelling):
    registry, text, wiki, markdown, calls = _build()
    registry.build("text", "one")
    registry.build("Plain", "two")
    wiki_model = registry.build("wikitext", "one")
    assert registry.clear_cache(spelling) == 2
    assert registry.clear_cache(spelling) == 0
    assert registry.build("wiki", "one") is wiki_model
    registry.build(spelling, "one")
    assert calls.count(("text", "one")) == 2
    assert registry.clear_cache("not-a-language") == 0
    from langdesk import RegistrationError

    with pytest.raises(RegistrationError):
        registry.clear_cache(3)


@pytest.mark.parametrize("spelling", TEXT_SPELLINGS)
def test_unregister_through_any_spelling_frees_every_name(spelling):
    registry, text, wiki, markdown, calls = _build()
    kept = registry.build("wiki", "one")
    registry.build("text", "one")
    assert registry.unregister(spelling) is text
    assert registry.descriptors() == (wiki, markdown)
    for gone in TEXT_SPELLINGS:
        assert registry.find(gone) is None
        assert registry.unregister(gone) is None
        assert registry.clear_cache(gone) == 0
    assert registry.build("wiki", "one") is kept
    assert calls == [("wiki", "one"), ("text", "one")]
    reused = registry.register(_ld("plain", "*.p", aliases=["Text", "TXT"]))
    assert registry.find("txt") is reused and registry.descriptors()[-1] is reused
    assert registry.build("text", "one") == "ONE"


@pytest.mark.parametrize("spelling", ["nonsense", "Plainly", "te xt", ""])
def test_unknown_alias_behaves_like_unknown_name(spelling):
    from langdesk import RegistrationError

    registry, *_ = _build()
    assert registry.find(spelling) is None
    with pytest.raises(RegistrationError):
        registry.build(spelling, "x")
    assert registry.unregister(spelling) is None
    assert registry.clear_cache(spelling) == 0
    with pytest.raises(RegistrationError):
        registry.for_filename("a.txt", preferred=spelling)


def test_preferred_alias_resolves_overlapping_languages():
    from langdesk import RegistrationError

    registry, text, wiki, markdown, calls = _build()
    with pytest.raises(RegistrationError, match="a.txt"):
        registry.for_filename("a.txt")
    for spelling in ("Plain", "PLAIN", "txt", "Text", "text"):
        assert registry.for_filename("a.txt", preferred=spelling) is text
    for spelling in ("wikitext", "WIKITEXT", "WIKI"):
        assert registry.for_filename("a.txt", preferred=spelling) is wiki
    assert registry.for_filename("a.md", preferred="md") is markdown
    assert registry.for_filename("a.md") is markdown
    for bad in ("md", "MARKDOWN", "unknown", 5):
        with pytest.raises(RegistrationError):
            registry.for_filename("a.txt", preferred=bad)
    with pytest.raises(RegistrationError):
        registry.for_filename("a.md", preferred="plain")


def test_workspace_load_and_classify_accept_aliases(tmp_path):
    from langdesk import RegistrationError, Workspace

    (tmp_path / "a.txt").write_text("one", encoding="utf-8")
    (tmp_path / "b.md").write_text("two", encoding="utf-8")
    registry, text, wiki, markdown, calls = _build()
    workspace = Workspace(tmp_path, registry)

    with pytest.raises(RegistrationError):
        workspace.load("a.txt")
    with pytest.raises(RegistrationError):
        workspace.classify()
    assert workspace.load("a.txt", preferred="PLAIN") == ["text", "one"]
    assert workspace.load("b.md", preferred="md") == "TWO"
    assert workspace.classify(preferred="plain") == {"a.txt": "Text", "b.md": "markdown"}
    assert workspace.classify(preferred="WikiText") == {"a.txt": "wiki", "b.md": "markdown"}
    assert list(workspace.classify(preferred="txt")) == ["a.txt", "b.md"]
    with pytest.raises(RegistrationError):
        workspace.load("a.txt", preferred="md")
    assert calls == [("text", "one")]

    registry.unregister("Plain")
    with pytest.raises(RegistrationError):
        workspace.load("a.txt", preferred="plain")
    assert workspace.classify() == {"a.txt": "wiki", "b.md": "markdown"}


BAD_ALIASES = {
    "blank": ["ok", ""],
    "spaces": ["   "],
    "non-string": [5],
    "none": [None],
    "equals-own-name": ["BRAND"],
    "repeated": ["dup", "DUP"],
}


@pytest.mark.parametrize("case", sorted(BAD_ALIASES))
@pytest.mark.parametrize("entry", ["register", "register_all", "replace"])
def test_invalid_aliases_are_rejected_without_changes(case, entry):
    from langdesk import RegistrationError

    registry, text, wiki, markdown, calls = _build()
    cached = registry.build("text", "one")
    before = registry.descriptors()
    name = "Text" if entry == "replace" else "brand"
    bad = _ld(name, "*.txt", aliases=BAD_ALIASES[case])
    if case == "equals-own-name":
        bad = _ld(name, "*.txt", aliases=[name.upper()])
    good = _ld("fresh", "*.fresh", aliases=["fresh-alias"])
    with pytest.raises(RegistrationError):
        if entry == "register":
            registry.register(bad)
        elif entry == "register_all":
            registry.register_all([good, bad])
        else:
            registry.replace(bad)
    assert registry.descriptors() == before
    assert all(a is b for a, b in zip(registry.descriptors(), before))
    assert registry.find("fresh") is None and registry.find("fresh-alias") is None
    assert registry.find("brand") is None
    assert registry.build("text", "one") is cached
    assert calls == [("text", "one")]


COLLIDING_DESCRIPTORS = {
    "name-equals-alias": lambda: _ld("PLAIN", "*.a"),
    "name-equals-name": lambda: _ld("WIKI", "*.a"),
    "alias-equals-name": lambda: _ld("newcomer", "*.a", aliases=["Markdown"]),
    "alias-equals-alias": lambda: _ld("newcomer", "*.a", aliases=["x", "TXT"]),
    "alias-equals-other-alias": lambda: _ld("newcomer", "*.a", aliases=["wikitext"]),
}


@pytest.mark.parametrize("case", sorted(COLLIDING_DESCRIPTORS))
@pytest.mark.parametrize("entry", ["register", "register_all_single", "register_all_after_valid"])
def test_name_and_alias_collisions_are_rejected_atomically(case, entry):
    from langdesk import RegistrationError

    registry, text, wiki, markdown, calls = _build()
    cached = registry.build("wiki", "one")
    before = registry.descriptors()
    clash = COLLIDING_DESCRIPTORS[case]()
    valid = _ld("valid-first", "*.vf", aliases=["vf"])
    with pytest.raises(RegistrationError):
        if entry == "register":
            registry.register(clash)
        elif entry == "register_all_single":
            registry.register_all([clash])
        else:
            registry.register_all([valid, clash])
    assert registry.descriptors() == before
    assert registry.find("valid-first") is None and registry.find("vf") is None
    assert registry.find("x") is None and registry.find("newcomer") is None
    assert registry.find("plain") is text and registry.find("wikitext") is wiki
    assert registry.build("wiki", "one") is cached


@pytest.mark.parametrize(
    "first,second",
    [
        (dict(name="n1", aliases=["shared"]), dict(name="n2", aliases=["SHARED"])),
        (dict(name="n1", aliases=["n2"]), dict(name="N2")),
        (dict(name="N1"), dict(name="other", aliases=["n1"])),
    ],
)
def test_collisions_inside_one_batch_register_nothing(first, second):
    from langdesk import RegistrationError

    registry, text, wiki, markdown, calls = _build()
    before = registry.descriptors()
    with pytest.raises(RegistrationError):
        registry.register_all([_ld(**first), _ld(**second)])
    assert registry.descriptors() == before
    assert registry.find("n1") is None and registry.find("n2") is None
    registry.register_all([_ld("n1", aliases=["a1"]), _ld("n2", aliases=["a2", "a3"])])
    assert [d.name for d in registry.descriptors()][-2:] == ["n1", "n2"]
    assert registry.find("A3").name == "n2"


@pytest.mark.parametrize(
    "replacement",
    [
        lambda: _ld("markdown", "*.md", aliases=["plain"]),
        lambda: _ld("markdown", "*.md", aliases=["WIKI"]),
        lambda: _ld("markdown", "*.md", aliases=["Text"]),
        lambda: _ld("brand-new", "*.b", aliases=["txt"]),
        lambda: _ld("PLAIN", "*.b"),
        lambda: _ld("MD", "*.b"),
    ],
)
def test_replace_rejects_collisions_with_other_languages(replacement):
    from langdesk import RegistrationError

    registry, text, wiki, markdown, calls = _build()
    cached = registry.build("markdown", "one")
    before = registry.descriptors()
    with pytest.raises(RegistrationError):
        registry.replace(replacement())
    assert registry.descriptors() == before
    assert registry.find("md") is markdown and registry.find("plain") is text
    assert registry.find("brand-new") is None
    assert registry.build("markdown", "one") is cached


def test_replace_moves_aliases_in_place_and_evicts_only_that_language():
    registry, text, wiki, markdown, calls = _build()
    wiki_model = registry.build("wiki", "one")
    registry.build("md", "one")
    registry.build("plain", "one")
    replacement = _ld(
        "TEXT", "*.txt", lambda body: ["new", body], aliases=["TXT", "fresh", "Spare"]
    )
    assert registry.replace(replacement) is text
    assert registry.descriptors() == (replacement, wiki, markdown)
    assert registry.descriptors()[0] is replacement
    assert registry.find("plain") is None
    for spelling in ("txt", "FRESH", "spare", "text"):
        assert registry.find(spelling) is replacement
    assert registry.build("fresh", "one") == ["new", "one"]
    assert registry.build("wiki", "one") is wiki_model
    # the released alias is free again
    other = registry.register(_ld("another", "*.q", aliases=["plain"]))
    assert registry.find("PLAIN") is other
    assert registry.replace(_ld("text", "*.txt", aliases=None)) is replacement
    for spelling in ("txt", "fresh", "spare"):
        assert registry.find(spelling) is None


def test_names_without_aliases_keep_published_behavior():
    from langdesk import RegistrationError

    registry, text, wiki, markdown, calls = _build()
    with pytest.raises(RegistrationError):
        registry.register(_ld("TEXT"))
    assert registry.register(_ld("zzz")).name == "zzz"
    assert registry.find("ZZZ").aliases == ()
    assert registry.replace(_ld("unknown")) is None
    assert registry.descriptors()[-1].name == "unknown"
    assert registry.unregister("ZZZ").name == "zzz"
    assert [d.name for d in registry.descriptors()] == ["Text", "wiki", "markdown", "unknown"]
