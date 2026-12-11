def test_workspace_applies_processor_registry(tmp_path):
    from langdesk import (
        LanguageDescriptor,
        LanguageRegistry,
        ProcessorDescriptor,
        ProcessorRegistry,
        Workspace,
    )
    calls = []

    def parser(text):
        calls.append(text)
        return text

    (tmp_path / "a.txt").write_text("  mixed  ", encoding="utf-8")
    languages = LanguageRegistry()
    languages.register(LanguageDescriptor("text", "*.txt", parser))
    processors = ProcessorRegistry()
    processors.register(ProcessorDescriptor("strip", str.strip, priority=2))
    processors.register(ProcessorDescriptor("upper", str.upper, priority=1))
    workspace = Workspace(tmp_path, languages, processors)
    assert workspace.load("a.txt") == "MIXED"
    assert workspace.load("a.txt") == "MIXED"
    assert calls == ["  mixed  "]
