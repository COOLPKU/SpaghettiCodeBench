import pytest


def test_descriptor_accepts_multiple_patterns():
    from langdesk import LanguageDescriptor, LanguageRegistry
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", ["*.txt", "*.text"]))
    descriptor = registry.find("text")
    assert descriptor.patterns == ("*.txt", "*.text")
    assert descriptor.matches("a.text")
    assert descriptor.matches("b.txt")
    assert not descriptor.matches("c.md")


def test_multiple_patterns_validated_element_wise():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    for patterns in (["*.ok", ""], ["*.ok", "  "], [7]):
        with pytest.raises(RegistrationError):
            registry.register(LanguageDescriptor("bad", patterns))
        assert len(registry) == 0
    registered = registry.register(LanguageDescriptor("ok", ["*.ok", "*.fine"]))
    assert registered.patterns == ("*.ok", "*.fine")
