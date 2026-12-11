def test_apply_runs_in_registration_order():
    from langdesk import ProcessorDescriptor, ProcessorRegistry
    registry = ProcessorRegistry()
    registry.register(ProcessorDescriptor("strip", lambda model: model.strip()))
    registry.register(ProcessorDescriptor("upper", lambda model: model.upper()))
    assert registry.apply("  mixed Case  ") == "MIXED CASE"


def test_apply_without_processors_returns_model():
    from langdesk import ProcessorRegistry
    marker = object()
    assert ProcessorRegistry().apply(marker) is marker
