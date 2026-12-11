import pytest


def test_config_is_copied_and_snapshotted(tmp_path):
    from datashelf import DataRoot

    source = {"encoding": "utf-8", "nested": {"items": [1, 2]}}
    root = DataRoot(tmp_path, config=source)
    assert root.config == source

    source["nested"]["items"].append(3)
    assert root.config["nested"]["items"] == [1, 2]

    snapshot = root.config
    snapshot["nested"]["items"].append(4)
    assert root.config["nested"]["items"] == [1, 2]
    assert root.config is not root.config
