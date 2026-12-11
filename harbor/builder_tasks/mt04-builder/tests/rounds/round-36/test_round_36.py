import gzip
import pytest


def test_round_36_compresses_payload():
    import gzip
    from tornado_core import gzip_bytes
    payload = b"hello" * 10
    assert gzip.decompress(gzip_bytes(payload)) == payload
    assert gzip_bytes(payload) == gzip_bytes(payload)
    assert gzip.decompress(gzip_bytes(b"")) == b""
