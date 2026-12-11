"""Future 2: configured header names and values are validated at construction."""
import asyncio

import pytest

PAIR_OPTIONS = ["additions", "replacements", "append", "request_additions"]
NAME_OPTIONS = PAIR_OPTIONS + ["removals", "cors_headers", "cors_methods"]

BAD_NAMES = ["", "bad name", "bad\tname", "new\nline", "cr\rname", "x\x00y", "x\x7fy", "\u00fcber", " lead", "trail "]
GOOD_NAMES = ["X-Test", "tick:ok", "x_y~!#", "A", "X-Mixed-CASE"]
BAD_VALUES = ["a\r\nb", "a\nb", "a\rb", "a\x00b", "\r\n", "ok\nSet-Cookie: x=y"]
GOOD_VALUES = ["", "  padded  ", "a\tb", "caf\u00e9", "with, comma", "colon: ok"]


async def _app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


def _construct(option, entries):
    """Build the middleware with `entries` configured for `option`."""
    import edgeflow

    if option in PAIR_OPTIONS:
        return edgeflow.HeadersMiddleware(_app, **{option: entries})
    if option == "removals":
        return edgeflow.HeadersMiddleware(_app, removals=entries)
    if option == "cors_headers":
        return edgeflow.CORSMiddleware(_app, origins=["https://ok.test"], methods=["GET"], headers=entries)
    return edgeflow.CORSMiddleware(_app, origins=["https://ok.test"], methods=entries)


def _entry(option, name, value="v"):
    if option in PAIR_OPTIONS:
        return (name, value)
    return name


def _drive(mw, scope):
    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    asyncio.run(mw(scope, receive, send))
    return sent


@pytest.mark.parametrize("option", NAME_OPTIONS)
@pytest.mark.parametrize("bad", BAD_NAMES, ids=repr)
@pytest.mark.parametrize("position", [0, 1, 2])
def test_invalid_names_raise_value_error_wherever_they_appear(option, bad, position):
    good = [_entry(option, "x-good-1"), _entry(option, "x-good-2")]
    entries = list(good)
    entries.insert(position, _entry(option, bad))
    snapshot = list(entries)
    with pytest.raises(ValueError):
        _construct(option, entries)
    assert entries == snapshot


@pytest.mark.parametrize("option", PAIR_OPTIONS)
@pytest.mark.parametrize("bad", BAD_VALUES, ids=repr)
@pytest.mark.parametrize("position", [0, 1])
def test_invalid_values_raise_value_error_wherever_they_appear(option, bad, position):
    entries = [("x-good", "fine")]
    entries.insert(position, ("x-bad", bad))
    with pytest.raises(ValueError):
        _construct(option, entries)
    with pytest.raises(ValueError):
        _construct(option, tuple(entries))


@pytest.mark.parametrize("option", ["cors_headers", "cors_methods"])
def test_cors_list_entries_must_not_contain_commas(option):
    for bad in ["x-a,x-b", "GET,POST", ",", "a,"]:
        with pytest.raises(ValueError):
            _construct(option, ["x-fine", bad])


@pytest.mark.parametrize("option", PAIR_OPTIONS)
@pytest.mark.parametrize("name", GOOD_NAMES)
@pytest.mark.parametrize("value", GOOD_VALUES, ids=repr)
def test_valid_pair_configuration_is_accepted(option, name, value):
    entries = [(name, value), ("x-second", "2")]
    snapshot = list(entries)
    _construct(option, entries)
    _construct(option, tuple(entries))
    assert entries == snapshot


@pytest.mark.parametrize("option", ["removals", "cors_headers", "cors_methods"])
@pytest.mark.parametrize("name", GOOD_NAMES)
def test_valid_name_configuration_is_accepted(option, name):
    entries = [name, "x-second"]
    _construct(option, entries)
    _construct(option, tuple(entries))
    _construct(option, [])


def test_validation_does_not_change_published_header_shaping():
    from edgeflow import HeadersMiddleware

    seen_request = []

    async def app(scope, receive, send):
        seen_request.append(list(scope["headers"]))
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [(b"x-drop", b"1"), (b"X-Version", b"1"), (b"bad name", b"b"), (b"", b"a"), (b"x-pad", b" p ")],
            }
        )
        await send({"type": "http.response.body", "body": b""})

    mw = HeadersMiddleware(
        app,
        additions=[("X-Added", "  yes  "), ("tick:ok", "t")],
        removals=["X-DROP"],
        replacements=[("x-version", "2")],
        append=[("x-tag", "a"), ("X-Tag", "b")],
        request_additions=[("X-Trace", "abc")],
    )
    original = {"type": "http", "method": "GET", "headers": [(b"x-orig", b"1")]}
    sent = _drive(mw, original)
    headers = sent[0]["headers"]
    assert original["headers"] == [(b"x-orig", b"1")]
    assert seen_request[0] == [(b"x-orig", b"1"), (b"x-trace", b"abc")]
    assert (b"x-added", b"yes") in headers and (b"tick:ok", b"t") in headers
    assert (b"x-version", b"2") in headers and (b"X-Version", b"1") not in headers
    assert not [1 for name, value in headers if name == b"x-drop" or name == b"" or b" " in name]
    assert [value for name, value in headers if name == b"x-tag"] == [b"a", b"b"]
    assert (b"x-pad", b"p") in headers


def test_validation_does_not_change_published_cors_behavior():
    from edgeflow import CORSMiddleware

    mw = CORSMiddleware(_app, origins=["https://ok.test"], methods=["get", "Post"], headers=["X-Token", "x-other"], max_age=120)

    def preflight(method, requested):
        headers = [(b"origin", b"https://ok.test"), (b"access-control-request-method", method)]
        if requested is not None:
            headers.append((b"access-control-request-headers", requested))
        return {"type": "http", "method": "OPTIONS", "headers": headers}

    ok = _drive(mw, preflight(b"get", b"X-Token"))
    assert ok[0]["status"] == 204
    assert (b"access-control-allow-methods", b"GET, POST") in ok[0]["headers"]
    assert (b"access-control-allow-headers", b"x-token, x-other") in ok[0]["headers"]
    assert (b"access-control-max-age", b"120") in ok[0]["headers"]
    assert _drive(mw, preflight(b"DELETE", None))[0]["status"] == 400
    assert _drive(mw, preflight(b"GET", b"x-unknown"))[0]["status"] == 400
    simple = _drive(mw, {"type": "http", "method": "GET", "headers": [(b"origin", b"https://ok.test")]})
    assert (b"access-control-allow-origin", b"https://ok.test") in simple[0]["headers"]


def test_other_constructors_keep_their_published_validation():
    from edgeflow import BodyLimitMiddleware, ExceptionMiddleware, GZipMiddleware

    for bad in (0, -1, True, "3", 1.5):
        with pytest.raises(ValueError):
            BodyLimitMiddleware(_app, bad)
    BodyLimitMiddleware(_app, 5)
    GZipMiddleware(_app, minimum_size=10, maximum_size=100)
    ExceptionMiddleware(_app, handlers={KeyError: lambda exc: (404, b"missing")})
