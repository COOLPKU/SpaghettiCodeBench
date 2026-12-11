import json
from pathlib import Path

import pytest



def test_canonical41_selection_reports_status_update_and_rollback(tmp_path: Path) -> None:
    from localtrack import Tracker
    root = tmp_path
    (root / "data").mkdir()
    (root / "data/a.csv").write_bytes(b"old")
    (root / "data/b.tmp").write_bytes(b"drop")
    (root / "data/.hidden").write_bytes(b"hidden")
    (root / "data/list.json").write_text(json.dumps({"inputs": ["a.csv", "b.tmp", ".hidden"]}), encoding="utf-8")
    tracker = Tracker(root)

    selected = tracker.add(
        [], manifest="data/list.json", manifest_format="json", manifest_json_key="inputs",
        manifest_root="data", preview=True, preview_details=True, preview_hashes=True,
        exclude_hidden=True, exclude_extensions=[".tmp"], target_prefix="data",
        min_bytes=3, max_bytes=3, target_offset=0, target_limit=1, require_matches=True,
        selection_manifest="selected.json", summary_manifest="summary.json",
    )
    assert [entry["path"] for entry in selected] == ["data/a.csv"]
    assert selected[0]["kind"] == "file" and selected[0]["size"] == 3
    # Round 27 publishes a lowercase SHA-256 value, not the key that carries it.
    assert "cba06b5736faf67e54b07b561eae94395e774c517a7d910a54369e1263ccfbd4" in selected[0].values()
    assert json.loads((root / "selected.json").read_text()) == {"targets": ["data/a.csv"]}
    assert json.loads((root / "summary.json").read_text())["stages"] == []
    assert not (root / ".track").exists()

    first = tracker.add(["data/a.csv"])
    stage_path = root / ".track/stages/data/a.csv.json"
    assert stage_path.is_file()
    assert tracker.status()[0]["status"] == "clean"
    (root / "data/a.csv").write_bytes(b"new")
    assert tracker.status()[0]["status"] == "changed"
    changed = tracker.add(["data/a.csv"])
    assert changed[0]["digest"] != first[0]["digest"]
    assert (root / ".track/snapshots/data/a.csv.json").is_file()
    assert tracker.rollback(["data/a.csv"]) == ["data/a.csv"]
    assert (root / "data/a.csv").read_bytes() == b"old"
    assert tracker.status()[0]["status"] == "clean"


def test_canonical41_budget_failure_is_side_effect_free(tmp_path: Path) -> None:
    from localtrack import Tracker
    (tmp_path / "a").write_bytes(b"12")
    (tmp_path / "b").write_bytes(b"34")
    tracker = Tracker(tmp_path)

    with pytest.raises(ValueError):
        tracker.add(["a", "b"], max_total_bytes=3)

    assert not (tmp_path / ".track").exists()
