def test_build_caches_by_language_and_text():
    from langdesk import LanguageDescriptor, LanguageRegistry
    calls = []

    def parser(text):
        calls.append(text)
        return {"text": text}

    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("jsonish", "*.j", parser))
    first = registry.build("jsonish", "one")
    second = registry.build("JSONISH", "one")
    assert first is second
    assert calls == ["one"]
    third = registry.build("jsonish", "two")
    assert third is not first
    assert calls == ["one", "two"]
