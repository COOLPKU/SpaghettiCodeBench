import pytest


def test_line_count_counts_physical_lines(tmp_path):
    from datashelf import DataRoot

    samples = {
        "three": (b"a\nb\nc", 3),
        "one": (b"a\n", 1),
        "empty": (b"", 0),
        "tail": (b"last", 1),
    }
    root = DataRoot(tmp_path)
    for name, (content, expected) in samples.items():
        (tmp_path / (name + ".bin")).write_bytes(content)
        assert root.line_count(name + ".bin") == expected
