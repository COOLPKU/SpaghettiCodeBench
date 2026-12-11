import pytest


def test_workspace_rejects_escaping_paths(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, Workspace
    calls = []
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt", lambda text: calls.append(text) or text))
    workspace = Workspace(tmp_path, registry)
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("secret", encoding="utf-8")
    for relative in ("../outside.txt", str(outside)):
        with pytest.raises(ValueError):
            workspace.load(relative)
    with pytest.raises(ValueError):
        workspace.load(None)
    assert calls == []
