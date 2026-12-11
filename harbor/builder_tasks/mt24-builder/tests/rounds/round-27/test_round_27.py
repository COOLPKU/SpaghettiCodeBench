import pytest


def test_clear_cache_targets_one_language():
    from langdesk import LanguageDescriptor, LanguageRegistry
    calls = []

    def parser(text):
        calls.append(text)
        return text

    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("one", "*.1", parser))
    registry.register(LanguageDescriptor("two", "*.2", parser))
    registry.build("one", "a")
    registry.build("two", "b")
    assert registry.clear_cache("ONE") == 1
    assert registry.clear_cache("one") == 0
    registry.build("one", "a")
    assert calls == ["a", "b", "a"]
    assert registry.clear_cache() == 2
    registry.build("two", "b")
    assert calls == ["a", "b", "a", "b"]


def test_clear_cache_rejects_bad_names():
    from langdesk import LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    with pytest.raises(RegistrationError):
        registry.clear_cache(3)
    assert registry.clear_cache() == 0
