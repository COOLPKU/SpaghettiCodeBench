import pytest


def test_priority_orders_candidates():
    from langdesk import LanguageDescriptor, LanguageRegistry
    registry = LanguageRegistry()
    low = registry.register(LanguageDescriptor("low", "*.m", priority=1))
    high = registry.register(LanguageDescriptor("high", "*.m", priority=5))
    tie = registry.register(LanguageDescriptor("tie", "*.m", priority=1))
    assert registry.candidates("x.m") == (high, low, tie)


def test_priority_resolves_selection_and_ties_stay_ambiguous():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("low", "*.m", priority=1))
    top = registry.register(LanguageDescriptor("high", "*.m", priority=4))
    assert registry.for_filename("x.m") is top
    registry.register(LanguageDescriptor("rival", "*.m", priority=4))
    with pytest.raises(RegistrationError):
        registry.for_filename("x.m")


def test_priority_must_be_an_integer():
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError
    registry = LanguageRegistry()
    for priority in ("1", 1.5, True):
        with pytest.raises(RegistrationError):
            registry.register(LanguageDescriptor("bad", "*.m", priority=priority))
    assert len(registry) == 0
