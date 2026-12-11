def test_workspace_caches_models(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, Workspace
    calls = []

    def parser(text):
        calls.append(text)
        return {"text": text}

    (tmp_path / "a.txt").write_text("one", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt", parser))
    workspace = Workspace(tmp_path, registry)
    first = workspace.load("a.txt")
    assert workspace.load("a.txt") is first
    assert calls == ["one"]
    (tmp_path / "a.txt").write_text("two", encoding="utf-8")
    assert workspace.load("a.txt") is first
