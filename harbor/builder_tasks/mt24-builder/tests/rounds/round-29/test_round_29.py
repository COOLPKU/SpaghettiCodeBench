import pytest


def test_registry_mutations_evict_cached_models():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("old", "*.m", lambda text: ("old", text)))
    original = registry.build("old", "data")
    replacement = LanguageDescriptor("old", "*.m", lambda text: ("new", text))
    assert registry.replace(replacement) is not None
    rebuilt = registry.build("old", "data")
    assert rebuilt == ("new", "data")
    assert rebuilt != original
    registry.unregister("old")
    with pytest.raises(RegistrationError):
        registry.build("old", "data")


def test_unregister_evicts_only_its_models():
    from langdesk import LanguageDescriptor, LanguageRegistry
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("one", "*.1", lambda text: text))
    registry.register(LanguageDescriptor("two", "*.2", lambda text: text))
    registry.build("one", "a")
    registry.build("two", "b")
    registry.unregister("one")
    assert registry.clear_cache() == 1
