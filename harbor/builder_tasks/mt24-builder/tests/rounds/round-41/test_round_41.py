import pytest


def test_workspace_revalidates_languages_before_cache(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, RegistrationError, Workspace
    (tmp_path / "a.txt").write_text("one", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt", str.upper))
    workspace = Workspace(tmp_path, registry)
    assert workspace.load("a.txt") == "ONE"
    assert workspace.load("a.txt") == "ONE"
    registry.unregister("text")
    assert workspace.paths() == ()
    with pytest.raises(RegistrationError):
        workspace.load("a.txt")
    registry.register(LanguageDescriptor("text", "*.txt", str.lower))
    workspace.invalidate("a.txt")
    assert workspace.load("a.txt") == "one"
