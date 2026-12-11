import pytest


def test_preferred_selects_between_matching_languages():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("first", "*.m"))
    second = registry.register(LanguageDescriptor("Second", "*.m"))
    with pytest.raises(RegistrationError):
        registry.for_filename("a.m")
    assert registry.for_filename("a.m", preferred="SECOND") is second


def test_preferred_must_match_and_be_a_name():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("first", "*.m"))
    registry.register(LanguageDescriptor("other", "*.o"))
    for preferred in ("other", "missing", 5):
        with pytest.raises(RegistrationError):
            registry.for_filename("a.m", preferred=preferred)
    assert registry.for_filename("a.m").name == "first"
