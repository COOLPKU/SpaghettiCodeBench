import pytest


def test_processor_unregister():
    from langdesk import ProcessorDescriptor, ProcessorRegistry, RegistrationError
    registry = ProcessorRegistry()
    upper = registry.register(ProcessorDescriptor("upper", str.upper))
    registry.register(ProcessorDescriptor("lower", str.lower))
    assert registry.unregister("UPPER") is upper
    assert registry.unregister("upper") is None
    assert registry.apply("AbC") == "abc"
    with pytest.raises(RegistrationError):
        registry.unregister(5)
