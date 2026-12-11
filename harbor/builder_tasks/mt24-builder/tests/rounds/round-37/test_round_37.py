import pytest


def test_workspace_preferred_language(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError, Workspace
    (tmp_path / "a.m").write_text("x", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("first", "*.m", lambda text: "first:" + text))
    registry.register(LanguageDescriptor("second", "*.m", lambda text: "second:" + text))
    workspace = Workspace(tmp_path, registry)
    with pytest.raises(RegistrationError):
        workspace.load("a.m")
    assert workspace.load("a.m", preferred="SECOND") == "second:x"


def test_workspace_preferred_must_exist(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError, Workspace
    (tmp_path / "a.m").write_text("x", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("first", "*.m", str.upper))
    workspace = Workspace(tmp_path, registry)
    with pytest.raises(RegistrationError):
        workspace.load("a.m", preferred="missing")
    assert workspace.load("a.m") == "X"
