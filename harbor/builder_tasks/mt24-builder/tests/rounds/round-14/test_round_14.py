import pytest


def test_unregister_returns_descriptor_and_supports_reuse():
    from langdesk import LanguageDescriptor, LanguageRegistry
    registry = LanguageRegistry()
    removed = registry.register(LanguageDescriptor("Temp", "*.t"))
    kept = registry.register(LanguageDescriptor("kept", "*.k"))
    assert registry.unregister("temp") is removed
    assert registry.unregister("temp") is None
    assert registry.descriptors() == (kept,)
    registry.register(LanguageDescriptor("temp", "*.t2"))
    assert registry.find("TEMP").patterns == ("*.t2",)


def test_unregister_requires_string_name():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("kept", "*.k"))
    with pytest.raises(RegistrationError):
        registry.unregister(None)
    assert len(registry) == 1
