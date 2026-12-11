def test_workspace_lists_matching_files(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, Workspace
    (tmp_path / "models").mkdir()
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "models" / "b.txt").write_text("b", encoding="utf-8")
    (tmp_path / "c.md").write_text("c", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt"))
    workspace = Workspace(tmp_path, registry)
    assert workspace.paths() == ("a.txt", "models/b.txt")


def test_workspace_without_languages_lists_nothing(tmp_path):
    from langdesk import LanguageRegistry, Workspace
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    assert Workspace(tmp_path, LanguageRegistry()).paths() == ()
