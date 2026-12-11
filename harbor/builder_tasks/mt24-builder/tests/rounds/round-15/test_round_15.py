import pytest


def test_replace_swaps_in_place():
    from langdesk import LanguageDescriptor, LanguageRegistry
    registry = LanguageRegistry()
    first = registry.register(LanguageDescriptor("A", "*.a", priority=1))
    second = registry.register(LanguageDescriptor("b", "*.b"))
    replacement = LanguageDescriptor("a", "*.new", priority=3)
    assert registry.replace(replacement) is first
    assert registry.descriptors() == (replacement, second)
    assert registry.find("A").patterns == ("*.new",)


def test_replace_appends_and_rejects_invalid_descriptors():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    existing = registry.register(LanguageDescriptor("kept", "*.k"))
    added = LanguageDescriptor("added", "*.x")
    assert registry.replace(added) is None
    assert registry.descriptors() == (existing, added)
    with pytest.raises(RegistrationError):
        registry.replace(LanguageDescriptor("kept", " "))
    assert registry.find("kept") is existing
