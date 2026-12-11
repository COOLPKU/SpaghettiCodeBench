import pytest


def test_open_bytes_returns_binary_stream(tmp_path):
    from datashelf import DataRoot, RootEscapeError

    (tmp_path / "data.bin").write_bytes(b"\x00abc")
    root = DataRoot(tmp_path)
    with root.open_bytes("data.bin") as stream:
        assert stream.read() == b"\x00abc"
        assert stream.closed is False

    with pytest.raises(FileNotFoundError):
        root.open_bytes("missing.bin")
    with pytest.raises(RootEscapeError):
        root.open_bytes("../data.bin")
