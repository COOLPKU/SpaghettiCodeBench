import pytest


def test_workspace_paths_case_policy(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, Workspace
    (tmp_path / "upper.TXT").write_text("x", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt"))
    workspace = Workspace(tmp_path, registry)
    assert workspace.paths() == ()
    assert workspace.paths(case_sensitive=False) == ("upper.TXT",)
    assert workspace.paths(case_sensitive=True) == ()
    with pytest.raises(TypeError):
        workspace.paths(case_sensitive="no")
