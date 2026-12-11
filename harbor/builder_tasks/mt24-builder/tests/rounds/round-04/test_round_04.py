def test_decorator_registers_and_returns_function():
    from langdesk import LanguageRegistry, language
    registry = LanguageRegistry()

    @language(registry, "upper", "*.up")
    def parse_up(text):
        return text.upper()

    assert parse_up("abc") == "ABC"
    descriptor = registry.find("upper")
    assert descriptor is not None
    assert descriptor.parser is parse_up
    assert descriptor.patterns == ("*.up",)
