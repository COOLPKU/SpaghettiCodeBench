import pytest


def test_processor_find_and_duplicate_rejection():
    from langdesk import ProcessorDescriptor, ProcessorRegistry, RegistrationError
    registry = ProcessorRegistry()
    strip = registry.register(ProcessorDescriptor("Strip", str.strip))
    assert registry.find("strip") is strip
    assert registry.find("missing") is None
    with pytest.raises(RegistrationError):
        registry.register(ProcessorDescriptor("STRIP", str.upper))
    assert registry.descriptors() == (strip,)
