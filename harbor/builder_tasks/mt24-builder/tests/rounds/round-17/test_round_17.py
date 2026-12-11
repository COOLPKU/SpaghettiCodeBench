import pytest


def test_processor_registry_registration_order():
    from langdesk import ProcessorDescriptor, ProcessorRegistry
    registry = ProcessorRegistry()
    first = registry.register(ProcessorDescriptor("strip", lambda model: model.strip()))
    second = registry.register(ProcessorDescriptor("upper", lambda model: model.upper()))
    assert registry.descriptors() == (first, second)
    assert len(registry) == 2


def test_processor_descriptor_validation():
    from langdesk import ProcessorDescriptor, ProcessorRegistry, RegistrationError
    registry = ProcessorRegistry()
    with pytest.raises(RegistrationError):
        registry.register("strip")
    with pytest.raises(RegistrationError):
        registry.register(ProcessorDescriptor("broken", None))
    assert len(registry) == 0
