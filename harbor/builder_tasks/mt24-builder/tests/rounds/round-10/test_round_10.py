import pytest


def test_single_match_resolution():
    from langdesk import LanguageDescriptor, LanguageRegistry
    registry = LanguageRegistry()
    descriptor = registry.register(LanguageDescriptor("only", "*.m"))
    assert registry.for_filename("file.m") is descriptor


def test_missing_and_ambiguous_lookups_fail():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    with pytest.raises(RegistrationError):
        registry.for_filename("file.m")
    registry.register(LanguageDescriptor("first", "*.m"))
    registry.register(LanguageDescriptor("second", "*.m"))
    with pytest.raises(RegistrationError) as caught:
        registry.for_filename("file.m")
    assert "file.m" in str(caught.value)
