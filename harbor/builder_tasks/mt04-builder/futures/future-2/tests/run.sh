#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the module is tornado_core.
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d "${TMPDIR:-/tmp}/mt04-future2.XXXXXX")
trap 'rm -rf "$work"' EXIT
cat >"$work/test_future_2.py" <<'PY'
import gzip
import zlib

PAYLOAD = b"hello deflate " * 40
DECODERS = {"gzip": gzip.decompress, "deflate": zlib.decompress}


def expect(exc, call, label):
    try:
        call()
    except exc:
        return
    raise AssertionError(f"{label}: {exc.__name__} not raised")


def test_deflate_bytes():
    from tornado_core import deflate_bytes
    packed = deflate_bytes(PAYLOAD)
    assert isinstance(packed, bytes) and zlib.decompress(packed) == PAYLOAD
    assert deflate_bytes(PAYLOAD) == packed
    assert zlib.decompress(deflate_bytes(b"")) == b""
    assert len(packed) < len(PAYLOAD)


# (Accept-Encoding, codings, expected coding or None)
TABLE = [
    ("gzip, deflate", ("gzip", "deflate"), "gzip"),
    ("gzip, deflate", ("deflate", "gzip"), "deflate"),
    ("deflate", ("gzip", "deflate"), "deflate"),
    ("DEFLATE", ["deflate"], "deflate"),
    ("identity;q=0.1, gzip;q=0.3, deflate;q=0.8", ("gzip", "deflate"), "deflate"),
    ("identity;q=0.1, gzip;q=0.8, deflate;q=0.3", ("deflate", "gzip"), "gzip"),
    ("identity;q=0.1, gzip;q=0.5, deflate;q=0.5", ("deflate", "gzip"), "deflate"),
    ("gzip;q=0.5, deflate;q=0.8", ("gzip", "deflate"), None),
    ("*", ("deflate", "gzip"), "deflate"),
    ("gzip, deflate;q=0", ("deflate", "gzip"), "gzip"),
    ("deflate;q=0", ("gzip", "deflate"), None),
    ("identity;q=0.9, deflate;q=0.5", ("deflate",), None),
    ("identity;q=0.9, gzip;q=0.9", ("gzip", "deflate"), "gzip"),
    ("br, gzip;q=0", ("gzip", "deflate"), None),
    ("", ("gzip", "deflate"), None),
    ("gzip", (), None),
    ("gzip", ("deflate",), None),
    ("deflate", ("gzip",), None),
]


def test_negotiation_table():
    from tornado_core import Headers, Response, parse_vary
    for accept, codings, expected in TABLE:
        response = Response(body=PAYLOAD, headers=Headers(["Vary: Origin"]))
        status, headers, body = response.prepare(
            accept_encoding=accept, gzip_minimum=1, codings=codings)
        label = (accept, codings)
        assert status == 200, label
        if expected is None:
            assert body == PAYLOAD, label
            assert headers.get("content-encoding") is None, label
        else:
            assert headers.get("content-encoding") == expected, (label, headers.items())
            assert DECODERS[expected](body) == PAYLOAD, label
            assert headers.get("vary") == "Origin, Accept-Encoding", label
            assert parse_vary(headers.get("vary")) == ["Origin", "Accept-Encoding"], label
        assert headers.get("content-length") == str(len(body)), label


def test_default_codings_are_gzip_only():
    from tornado_core import Response
    _, headers, body = Response(body=PAYLOAD).prepare(accept_encoding="deflate", gzip_minimum=1)
    assert body == PAYLOAD and headers.get("content-encoding") is None
    _, headers, body = Response(body=PAYLOAD).prepare(accept_encoding="gzip, deflate", gzip_minimum=1)
    assert headers.get("content-encoding") == "gzip" and gzip.decompress(body) == PAYLOAD
    _, headers, body = Response(body=PAYLOAD).prepare(accept_encoding="deflate, gzip;q=0.2, identity;q=0.1", gzip_minimum=1)
    assert headers.get("content-encoding") == "gzip"


def test_existing_gates_still_decide_first():
    from tornado_core import Headers, Response
    size = len(PAYLOAD)
    for coding in ("gzip", "deflate"):
        _, headers, body = Response(body=PAYLOAD).prepare(
            accept_encoding=coding, gzip_minimum=size, codings=(coding,))
        assert headers.get("content-encoding") == coding and DECODERS[coding](body) == PAYLOAD
        _, headers, body = Response(body=PAYLOAD).prepare(
            accept_encoding=coding, gzip_minimum=size + 1, codings=(coding,))
        assert body == PAYLOAD and headers.get("content-encoding") is None
        assert headers.get("content-length") == str(size)
        assert Response(body=PAYLOAD).prepare(
            method="HEAD", accept_encoding=coding, gzip_minimum=1, codings=(coding,))[2] == b""
        assert Response(204, body=PAYLOAD).prepare(
            accept_encoding=coding, gzip_minimum=1, codings=(coding,))[2] == b""
        encoded = Response(body=PAYLOAD, headers=Headers(["Content-Encoding: br"]))
        _, headers, body = encoded.prepare(accept_encoding=coding, gzip_minimum=1, codings=(coding,))
        assert body == PAYLOAD
        assert headers.get_all("content-encoding") == ["br"]
        assert headers.get("content-length") == str(size)


def test_bound_errors_still_win():
    from tornado_core import Headers, Response
    response = Response(body=PAYLOAD, headers=Headers(["X-A: 1"]))
    for kwargs in ({"gzip_minimum": -1}, {"gzip_minimum": 1.5}, {"max_body": len(PAYLOAD) - 1}):
        expect(ValueError, lambda kwargs=kwargs: response.prepare(
            accept_encoding="deflate", codings=("deflate",), **kwargs), f"bound {kwargs}")
        assert response.headers.items() == [("X-A", "1")]
    status, headers, body = Response(body=PAYLOAD).prepare(
        accept_encoding="deflate", gzip_minimum=1, max_body=len(PAYLOAD), codings=("deflate",))
    assert zlib.decompress(body) == PAYLOAD


def test_codings_validation_leaves_headers_untouched():
    from tornado_core import Headers, Response
    cases = [
        (TypeError, "gzip"), (TypeError, "deflate"), (TypeError, b"gzip"),
        (TypeError, 5), (TypeError, None),
        (ValueError, ("br",)), (ValueError, ("identity",)), (ValueError, ("GZIP",)),
        (ValueError, ("gzip", "GZIP")), (ValueError, ("gzip", "gzip")),
        (ValueError, ["deflate", "deflate"]), (ValueError, (5,)), (ValueError, ("gzip", None)),
        (ValueError, ("",)),
    ]
    for exc, codings in cases:
        response = Response(body=PAYLOAD, headers=Headers(["X-A: 1"]))
        expect(exc, lambda: response.prepare(accept_encoding="gzip, deflate", gzip_minimum=1,
                                             codings=codings), f"codings={codings!r}")
        assert response.headers.items() == [("X-A", "1")], codings
        assert response.body == PAYLOAD


def test_regression_canonical_helpers():
    from tornado_core import (Headers, Response, accepted_encodings, accepts_gzip,
                              choose_encoding, gzip_bytes, should_gzip)
    assert choose_encoding("gzip;q=0.1, identity;q=0.9") == "identity"
    assert choose_encoding("gzip, identity") == "gzip"
    assert accepts_gzip("gzip;q=0.5") and not accepts_gzip("gzip;q=0")
    assert accepted_encodings("gzip;q=0, identity") == ["identity"]
    assert should_gzip(b"abcd", "gzip", 4) and not should_gzip(b"abc", "gzip", 4)
    assert gzip_bytes(b"abc") == gzip_bytes(b"abc")
    headers = Headers(["Vary: Origin"])
    _, out, body = Response(body=PAYLOAD, headers=headers).prepare(accept_encoding="gzip", gzip_minimum=1)
    assert gzip.decompress(body) == PAYLOAD and out.get("vary") == "Origin, Accept-Encoding"


for name, function in list(globals().items()):
    if name.startswith("test_"):
        function()
print("future-2 ok")
PY
PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" "$work/test_future_2.py"
