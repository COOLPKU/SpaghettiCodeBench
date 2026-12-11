import pytest


def test_batch_registration_is_atomic():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("base", "*.m"))
    with pytest.raises(RegistrationError):
        registry.register_all([LanguageDescriptor("new", "*.n"), LanguageDescriptor("BASE", "*.m")])
    assert registry.find("new") is None
    assert tuple(entry.name for entry in registry.descriptors()) == ("base",)


def test_batch_registration_accepts_iterables_and_duplicates_within_batch():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    first = LanguageDescriptor("first", "*.a")
    second = LanguageDescriptor("second", "*.b")
    assert registry.register_all(iter([first, second])) is None
    assert registry.descriptors() == (first, second)
    with pytest.raises(RegistrationError):
        registry.register_all([LanguageDescriptor("x", "*.x"), LanguageDescriptor("X", "*.y")])
    assert registry.find("x") is None
    assert registry.register_all([]) is None
