def test_candidates_follow_registration_order():
    from langdesk import LanguageDescriptor, LanguageRegistry
    registry = LanguageRegistry()
    first = registry.register(LanguageDescriptor("first", "*.m"))
    second = registry.register(LanguageDescriptor("second", "*.m"))
    third = registry.register(LanguageDescriptor("third", "*.z"))
    assert registry.candidates("a.m") == (first, second)
    assert registry.candidates("a.z") == (third,)
    assert registry.candidates("a.none") == ()
