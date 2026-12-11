import pytest


def test_workspace_load_uses_language_parser(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, Workspace
    (tmp_path / "note.txt").write_text("hello", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt", lambda text: text.upper()))
    assert Workspace(tmp_path, registry).load("note.txt") == "HELLO"


def test_workspace_load_reports_unmatched_and_missing(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError, Workspace
    (tmp_path / "note.md").write_text("hello", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt", str.upper))
    workspace = Workspace(tmp_path, registry)
    with pytest.raises(RegistrationError):
        workspace.load("note.md")
    with pytest.raises(FileNotFoundError):
        workspace.load("absent.txt")
    registry.register(LanguageDescriptor("meta", "*.meta"))
    (tmp_path / "meta.meta").write_text("x", encoding="utf-8")
    with pytest.raises(RegistrationError):
        workspace.load("meta.meta")
