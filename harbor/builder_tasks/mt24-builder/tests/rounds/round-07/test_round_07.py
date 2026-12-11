import pytest


def test_pattern_validation_rejects_blank_patterns():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    for pattern in ("", "   "):
        with pytest.raises(RegistrationError):
            registry.register(LanguageDescriptor("bad", pattern))
        assert len(registry) == 0
    registry.register(LanguageDescriptor("plain", None))
    registry.register(LanguageDescriptor("txt", "*.txt"))
    assert registry.find("plain").patterns == ()
    assert registry.find("txt").matches("a.txt")


def test_invalid_patterns_leave_registry_unchanged():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("kept", "*.k"))
    with pytest.raises(RegistrationError):
        registry.register(LanguageDescriptor("new", " "))
    assert registry.find("new") is None
    assert len(registry) == 1
