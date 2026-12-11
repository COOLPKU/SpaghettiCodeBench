import pytest


def test_processor_replace_keeps_position():
    from langdesk import ProcessorDescriptor, ProcessorRegistry, RegistrationError
    registry = ProcessorRegistry()
    first = registry.register(ProcessorDescriptor("first", lambda model: model + "1"))
    second = registry.register(ProcessorDescriptor("second", lambda model: model + "2"))
    replacement = ProcessorDescriptor("FIRST", lambda model: model + "X", priority=0)
    assert registry.replace(replacement) is first
    assert registry.descriptors() == (replacement, second)
    assert registry.apply("a") == "aX2"
    with pytest.raises(RegistrationError):
        registry.replace(ProcessorDescriptor("second", None))
    assert registry.find("second") is second
