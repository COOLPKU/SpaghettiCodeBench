import pytest


def test_invalid_language_names_are_rejected():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    for name in (None, 7, "", "   "):
        with pytest.raises(RegistrationError):
            registry.register(LanguageDescriptor(name, "*.t"))
        assert len(registry) == 0
    registry.register(LanguageDescriptor("valid", "*.t"))
    assert registry.find("VALID").name == "valid"


def test_bad_name_does_not_replace_existing_registration():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    kept = registry.register(LanguageDescriptor("kept", "*.k"))
    with pytest.raises(RegistrationError):
        registry.register(LanguageDescriptor("   ", "*.k"))
    assert registry.find("kept") is kept
    assert len(registry) == 1
