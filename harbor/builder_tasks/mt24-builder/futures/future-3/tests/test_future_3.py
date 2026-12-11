"""Future-3 checks: partial workspace loading reports every failure."""

import pytest


def _workspace(root):
    from langdesk import LanguageDescriptor, LanguageRegistry, Workspace

    calls = {"ok": 0, "boom": 0}

    def text_parser(text):
        if text == "boom":
            calls["boom"] += 1
            raise ValueError("broken text")
        calls["ok"] += 1
        return "T:" + text

    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("text", "*.txt", text_parser))
    registry.register(LanguageDescriptor("markdown", "*.md", str.upper))
    return Workspace(root, registry), calls


def test_collects_models_and_errors_without_aborting(tmp_path):
    (tmp_path / "a.txt").write_text("ok", encoding="utf-8")
    (tmp_path / "b.txt").write_text("boom", encoding="utf-8")
    (tmp_path / "c.md").write_text("doc", encoding="utf-8")
    (tmp_path / "nested").mkdir()
    (tmp_path / "nested" / "d.txt").write_text("also", encoding="utf-8")
    workspace, _ = _workspace(tmp_path)

    models, errors = workspace.load_all_reporting_errors()
    assert models == {"a.txt": "T:ok", "c.md": "DOC", "nested/d.txt": "T:also"}
    assert list(models) == ["a.txt", "c.md", "nested/d.txt"]
    assert list(errors) == ["b.txt"]
    assert isinstance(errors["b.txt"], ValueError)
    assert str(errors["b.txt"]) == "broken text"
    assert set(models) | set(errors) == set(workspace.paths())
    assert not (set(models) & set(errors))


def test_reuses_cache_for_successes_and_retries_failures(tmp_path):
    (tmp_path / "a.txt").write_text("ok", encoding="utf-8")
    (tmp_path / "b.txt").write_text("boom", encoding="utf-8")
    workspace, calls = _workspace(tmp_path)

    first_models, first_errors = workspace.load_all_reporting_errors()
    assert calls == {"ok": 1, "boom": 1}
    second_models, second_errors = workspace.load_all_reporting_errors()
    assert second_models["a.txt"] is first_models["a.txt"]
    assert calls == {"ok": 1, "boom": 2}
    assert second_errors["b.txt"] is not first_errors["b.txt"]
    assert str(second_errors["b.txt"]) == "broken text"


def test_records_classification_failures_and_keeps_sweeping(tmp_path):
    from langdesk import (
        LanguageDescriptor,
        LanguageRegistry,
        RegistrationError,
        Workspace,
    )

    (tmp_path / "amb.amb").write_text("x", encoding="utf-8")
    (tmp_path / "ok.txt").write_text("fine", encoding="utf-8")
    (tmp_path / "zz.amb").write_text("y", encoding="utf-8")
    registry = LanguageRegistry()
    registry.register(LanguageDescriptor("one", "*.amb", priority=3))
    registry.register(LanguageDescriptor("two", "*.amb", priority=3))
    registry.register(LanguageDescriptor("text", "*.txt", str.upper))
    workspace = Workspace(tmp_path, registry)

    models, errors = workspace.load_all_reporting_errors()
    assert models == {"ok.txt": "FINE"}
    assert list(errors) == ["amb.amb", "zz.amb"]
    for error in errors.values():
        assert isinstance(error, RegistrationError)
        assert "one" in str(error) and "two" in str(error)


def test_empty_workspace_and_regression_contracts(tmp_path):
    from langdesk import LanguageDescriptor, LanguageRegistry, Workspace

    (tmp_path / "a.txt").write_text("ok", encoding="utf-8")
    (tmp_path / "b.txt").write_text("boom", encoding="utf-8")
    workspace, _ = _workspace(tmp_path)

    (tmp_path / "blank").mkdir()
    empty = Workspace(tmp_path / "blank", LanguageRegistry())
    assert empty.load_all_reporting_errors() == ({}, {})

    with pytest.raises(ValueError, match="broken text"):
        workspace.load("b.txt")
    with pytest.raises(ValueError, match="broken text"):
        workspace.load_all()
    models, errors = workspace.load_all_reporting_errors()
    assert list(models) == ["a.txt"]
    workspace.invalidate()
    models_again, _ = workspace.load_all_reporting_errors()
    assert models_again["a.txt"] == "T:ok"
