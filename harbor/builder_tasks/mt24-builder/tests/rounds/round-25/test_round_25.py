import pytest


def test_build_uses_registered_parser():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("upper", "*.up", str.upper))
    assert registry.build("UPPER", "mixed") == "MIXED"
    with pytest.raises(RegistrationError):
        registry.build("missing", "text")
    registry.register(LanguageDescriptor("meta", "*.meta"))
    with pytest.raises(RegistrationError):
        registry.build("meta", "text")
