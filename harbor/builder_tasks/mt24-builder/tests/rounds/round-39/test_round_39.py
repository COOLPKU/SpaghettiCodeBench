import pytest


def test_workspace_classify_reports_languages(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError, Workspace
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "b.md").write_text("b", encoding="utf-8")
    (tmp_path / "c.data").write_text("c", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt", str.upper))
    registry.register(LanguageDescriptor("markdown", "*.md", str.upper))
    workspace = Workspace(tmp_path, registry)
    assert workspace.classify() == {"a.txt": "text", "b.md": "markdown"}
    registry.register(LanguageDescriptor("chalks", "*.md", str.lower))
    with pytest.raises(RegistrationError):
        workspace.classify()
    assert workspace.classify(preferred="markdown") == {"a.txt": "text", "b.md": "markdown"}
