import pytest


def test_registry_preserves_registration_order():
    from langdesk import LanguageDescriptor, LanguageRegistry
    registry = LanguageRegistry()
    first = registry.register(LanguageDescriptor("alpha", "*.a"))
    second = registry.register(LanguageDescriptor("beta", "*.b"))
    assert registry.descriptors() == (first, second)
    assert len(registry) == 2


def test_registry_rejects_non_descriptor():
    from langdesk import LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    with pytest.raises(RegistrationError):
        registry.register("alpha")
    assert len(registry) == 0
