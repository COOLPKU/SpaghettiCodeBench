def test_workspace_invalidate_one_path(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, Workspace
    calls = []

    def parser(text):
        calls.append(text)
        return text

    (tmp_path / "a.txt").write_text("one", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt", parser))
    workspace = Workspace(tmp_path, registry)
    workspace.load("a.txt")
    assert workspace.invalidate("a.txt") == 1
    assert workspace.invalidate("a.txt") == 0
    (tmp_path / "a.txt").write_text("two", encoding="utf-8")
    assert workspace.load("a.txt") == "two"
    assert calls == ["one", "two"]


def test_workspace_invalidate_all(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, Workspace
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt", lambda text: text))
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "b.txt").write_text("b", encoding="utf-8")
    workspace = Workspace(tmp_path, registry)
    workspace.load("a.txt")
    workspace.load("b.txt")
    assert workspace.invalidate() == 2
    assert workspace.invalidate() == 0
