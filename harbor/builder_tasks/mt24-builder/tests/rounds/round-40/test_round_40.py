def test_workspace_paths_recursive_option(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, Workspace
    (tmp_path / "top.txt").write_text("t", encoding="utf-8")
    (tmp_path / "nested").mkdir()
    (tmp_path / "nested" / "deep.txt").write_text("d", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt"))
    workspace = Workspace(tmp_path, registry)
    assert workspace.paths() == ("nested/deep.txt", "top.txt")
    assert workspace.paths(recursive=False) == ("top.txt",)
