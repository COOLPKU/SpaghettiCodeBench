import pytest


def test_priority_orders_processor_application():
    from langdesk import ProcessorDescriptor, ProcessorRegistry
    registry = ProcessorRegistry()
    registry.register(ProcessorDescriptor("wrap", lambda model: "[" + model + "]", priority=1))
    registry.register(ProcessorDescriptor("upper", str.upper, priority=5))
    assert registry.apply("ab") == "[AB]"
    assert registry.ordered() == (registry.find("upper"), registry.find("wrap"))


def test_processor_priority_validation():
    from langdesk import ProcessorDescriptor, ProcessorRegistry, RegistrationError
    registry = ProcessorRegistry()
    for priority in ("2", None, True):
        with pytest.raises(RegistrationError):
            registry.register(ProcessorDescriptor("bad", str.upper, priority=priority))
    assert len(registry) == 0
