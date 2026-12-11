import gzip
import pytest


def test_round_19_merges_vary():
    from tornado_core import Headers, merge_vary
    headers = Headers(["Vary: Origin"])
    merge_vary(headers, "Accept-Encoding")
    merge_vary(headers, "accept-encoding")
    assert headers.get("Vary") == "Origin, Accept-Encoding"
    starred = Headers(["Vary: *"])
    merge_vary(starred, "Accept-Encoding")
    assert starred.get("Vary") == "*"
