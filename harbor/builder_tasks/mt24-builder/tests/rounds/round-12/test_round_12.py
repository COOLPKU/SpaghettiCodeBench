import pytest


def test_case_policy_option():
    from langdesk import LanguageDescriptor, LanguageRegistry
    registry = LanguageRegistry()
    descriptor = registry.register(LanguageDescriptor("upper", "*.TXT"))
    assert registry.candidates("a.txt") == ()
    assert registry.candidates("A.TXT", case_sensitive=True) == (descriptor,)
    assert registry.candidates("a.txt", case_sensitive=False) == (descriptor,)
    assert registry.for_filename("a.txt", case_sensitive=False) is descriptor


def test_case_policy_type_is_checked():
    from langdesk import LanguageDescriptor, LanguageRegistry
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("txt", "*.txt"))
    for value in (1, "yes", []):
        with pytest.raises(TypeError):
            registry.candidates("a.txt", case_sensitive=value)
        with pytest.raises(TypeError):
            registry.for_filename("a.txt", case_sensitive=value)
