import pytest


def test_processor_batch_registration_is_atomic():
    from langdesk import ProcessorDescriptor, ProcessorRegistry, RegistrationError
    registry = ProcessorRegistry()
    registry.register(ProcessorDescriptor("base", str.upper))
    with pytest.raises(RegistrationError):
        registry.register_all([ProcessorDescriptor("new", str.lower), ProcessorDescriptor("BASE", str.title)])
    assert registry.find("new") is None
    with pytest.raises(RegistrationError):
        registry.register_all([ProcessorDescriptor("ok", str.lower), ProcessorDescriptor("bad", None)])
    assert registry.find("ok") is None
    entries = [ProcessorDescriptor("first", str.lower), ProcessorDescriptor("second", str.upper)]
    assert registry.register_all(iter(entries)) is None
    assert registry.descriptors()[1:] == tuple(entries)
