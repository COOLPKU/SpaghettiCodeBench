import pytest


def test_descriptor_matches_single_pattern():
    from langdesk import LanguageDescriptor
    descriptor = LanguageDescriptor("notes", "*.txt")
    assert descriptor.matches("notes.txt")
    assert descriptor.matches("dir/notes.txt")
    assert not descriptor.matches("notes.md")


def test_patternless_descriptor_never_matches():
    from langdesk import LanguageDescriptor, RegistrationError
    descriptor = LanguageDescriptor("metadata", None)
    assert descriptor.patterns == ()
    assert not descriptor.matches("anything.txt")
    assert issubclass(RegistrationError, Exception)
    with pytest.raises(RegistrationError):
        raise RegistrationError("boom")
