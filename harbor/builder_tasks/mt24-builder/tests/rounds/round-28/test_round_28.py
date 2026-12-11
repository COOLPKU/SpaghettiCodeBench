def test_build_refresh_forces_reparse():
    from langdesk import LanguageDescriptor, LanguageRegistry
    calls = []

    def parser(text):
        calls.append(text)
        return list(text)

    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("chars", "*.c", parser))
    first = registry.build("chars", "ab")
    refreshed = registry.build("chars", "ab", refresh=True)
    assert refreshed == ["a", "b"]
    assert refreshed is not first
    assert calls == ["ab", "ab"]
    assert registry.build("chars", "ab") is refreshed
