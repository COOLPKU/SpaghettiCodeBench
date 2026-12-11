import pytest


def test_find_is_case_insensitive():
    from langdesk import LanguageDescriptor, LanguageRegistry
    registry = LanguageRegistry()
    descriptor = registry.register(LanguageDescriptor("Markup", "*.mk"))
    assert registry.find("markup") is descriptor
    assert registry.find("MARKUP") is descriptor
    assert registry.find("other") is None
    assert registry.find(None) is None


def test_duplicate_names_are_rejected():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    first = registry.register(LanguageDescriptor("markup", "*.mk"))
    with pytest.raises(RegistrationError):
        registry.register(LanguageDescriptor("MARKUP", "*.other"))
    assert registry.find("markup") is first
    assert len(registry) == 1
