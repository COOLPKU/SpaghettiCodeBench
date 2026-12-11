def test_workspace_load_all(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, Workspace
    (tmp_path / "b.txt").write_text("bee", encoding="utf-8")
    (tmp_path / "a.txt").write_text("ay", encoding="utf-8")
    (tmp_path / "skip.md").write_text("skipped", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt", str.upper))
    workspace = Workspace(tmp_path, registry)
    models = workspace.load_all()
    assert list(models) == ["a.txt", "b.txt"]
    assert models == {"a.txt": "AY", "b.txt": "BEE"}
