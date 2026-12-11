import pytest


def test_apply_subset_follows_registry_order():
    from langdesk import ProcessorDescriptor, ProcessorRegistry, RegistrationError
    calls = []

    def make(tag):
        def run(model):
            calls.append(tag)
            return model + tag
        return run

    registry = ProcessorRegistry()
    registry.register(ProcessorDescriptor("first", make("1"), priority=3))
    registry.register(ProcessorDescriptor("second", make("2"), priority=1))
    registry.register(ProcessorDescriptor("third", make("3"), priority=2))
    assert registry.apply("x", names=["second", "first"]) == "x12"
    assert calls == ["1", "2"]
    calls.clear()
    with pytest.raises(RegistrationError):
        registry.apply("x", names=["first", "missing"])
    assert calls == []
    assert registry.apply("x") == "x132"
    assert calls == ["1", "3", "2"]


def test_apply_rejects_malformed_selection():
    from langdesk import ProcessorDescriptor, ProcessorRegistry, RegistrationError
    registry = ProcessorRegistry()
    registry.register(ProcessorDescriptor("keep", lambda model: model))
    with pytest.raises(RegistrationError):
        registry.apply("x", names="keep")
    with pytest.raises(RegistrationError):
        registry.apply("x", names=[1])
