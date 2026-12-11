"""Future 5: get_params on_error="collect" gathers every field error."""
import io
import json


def make_request(query="", json_body=None):
    from wsgibound import Request

    environ = {"REQUEST_METHOD": "POST", "PATH_INFO": "/", "QUERY_STRING": query}
    if json_body is not None:
        body = json.dumps(json_body).encode("utf-8")
        environ.update({"CONTENT_TYPE": "application/json", "CONTENT_LENGTH": str(len(body)),
                        "wsgi.input": io.BytesIO(body)})
    return Request(environ)


def collect_errors(call):
    from wsgibound import BadRequest

    try:
        call()
    except BadRequest as exc:
        return exc
    raise AssertionError("expected BadRequest")


SCHEMA = {
    "ok": {"default": "d"},
    "need": {"required": True},
    "age": {"type": int, "required": True},
    "level": {"type": int, "choices": (1, 2, 3), "required": True},
    "size": {"type": int, "minimum": 1, "maximum": 10, "required": True},
    "tags": {"many": True, "min_items": 2},
    "ids": {"many": True, "type": int, "required": True},
    "soft": {"type": int, "default": 5},
    "gone": {"many": True, "required": True},
}
QUERY = "age=x&level=9&size=0&tags=a&ids=1&ids=zz&soft=bad&ok=fine"
EXPECTED_FAILED = ["need", "age", "level", "size", "tags", "ids", "gone"]


def main():
    from wsgibound import BadRequest

    # --- default mode keeps raising the first problem ------------------------
    exc = collect_errors(lambda: make_request(QUERY).get_params(SCHEMA))
    assert exc.status == 400
    exc = collect_errors(lambda: make_request(QUERY).get_params(SCHEMA, on_error="raise"))
    assert exc.status == 400

    # --- collect: every failing field is reported, in schema order -----------
    exc = collect_errors(lambda: make_request(QUERY).get_params(SCHEMA, on_error="collect"))
    assert exc.status == 400
    assert isinstance(exc.errors, dict)
    assert list(exc.errors) == EXPECTED_FAILED, list(exc.errors)
    for message in exc.errors.values():
        assert isinstance(message, str) and message
    assert isinstance(str(exc), str) and str(exc)

    # --- fields that pass are never reported; a fully valid request works ----
    good = make_request("need=1&age=3&level=2&size=5&tags=a&tags=b&ids=1&gone=g")
    expected = {"ok": "d", "need": "1", "age": 3, "level": 2, "size": 5,
                "tags": ["a", "b"], "ids": [1], "soft": 5, "gone": ["g"]}
    assert good.get_params(SCHEMA, on_error="collect") == expected
    assert list(good.get_params(SCHEMA, on_error="collect")) == list(SCHEMA)
    assert good.get_params(SCHEMA) == expected

    # --- exactly one failing field --------------------------------------------
    one = make_request("need=1&age=3&level=2&size=5&tags=a&tags=b&ids=1&gone=g&ids=bad")
    exc = collect_errors(lambda: one.get_params(SCHEMA, on_error="collect"))
    assert list(exc.errors) == ["ids"]

    # --- partial: absent fields are skipped, present invalid ones collected ---
    exc = collect_errors(lambda: make_request("age=x&size=99").get_params(
        SCHEMA, partial=True, on_error="collect"))
    assert list(exc.errors) == ["age", "size"]
    assert make_request("ok=1").get_params(SCHEMA, partial=True, on_error="collect") == {"ok": "1"}

    # --- other sources and aliases flow through the same collection ----------
    schema = {
        "a": {"source": "json", "type": int, "required": True},
        "b": {"source": ("query", "json"), "aliases": ("bb",), "required": True},
        "c": {"source": "json", "many": True, "type": int, "required": True},
        "d": {"source": "json", "default": "dd"},
    }
    request = make_request("bb=ok", json_body={"a": "nope", "c": [1, "x"]})
    exc = collect_errors(lambda: request.get_params(schema, on_error="collect"))
    assert list(exc.errors) == ["a", "c"]
    request = make_request("", json_body={"a": 1, "c": [2]})
    exc = collect_errors(lambda: request.get_params(schema, on_error="collect"))
    assert list(exc.errors) == ["b"]

    # --- configuration errors stay immediate ValueErrors ----------------------
    request = make_request("age=x")
    for bad in ("other", "COLLECT", None, True, 1):
        try:
            request.get_params({"age": {"type": int}}, on_error=bad)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid on_error %r must raise ValueError" % (bad,))
    for kwargs in ({}, {"on_error": "collect"}):
        try:
            request.get_params({"age": {"required": True, "type": int}, "x": {"bogus": 1}}, **kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError("unknown schema option must raise ValueError")
    # a non-field problem in a validator is not swallowed
    def explode(value):
        raise RuntimeError("validator exploded")

    try:
        make_request("a=1&n=x").get_params(
            {"n": {"type": int, "required": True}, "a": {"validate": explode}}, on_error="collect")
    except RuntimeError:
        pass
    else:
        raise AssertionError("non-BadRequest errors must propagate")

    # --- unknown-key rejection is unchanged and happens before extraction -----
    request = make_request("age=x&extra=1")
    try:
        request.get_params({"age": {"type": int, "required": True}}, unknown="raise",
                           on_error="collect")
    except BadRequest as error:
        assert error.status == 400
    else:
        raise AssertionError("unknown key must be rejected")

    # --- bind_params: same option, nothing published on failure ----------------
    request = make_request("need=1&age=3&level=2&size=5&tags=a&tags=b&ids=1&gone=g")
    assert request.bind_params(SCHEMA, on_error="collect") == expected
    assert request.params == expected
    broken = make_request(QUERY)
    exc = collect_errors(lambda: broken.bind_params(SCHEMA, on_error="collect"))
    assert list(exc.errors) == EXPECTED_FAILED
    assert broken.params == {}
    exc = collect_errors(lambda: broken.bind_params(SCHEMA, on_error="collect", namespace="ns"))
    assert list(exc.errors) == EXPECTED_FAILED
    assert broken.params == {}
    collect_errors(lambda: broken.bind_params(SCHEMA))
    assert broken.params == {}
    ok = make_request("need=1&age=3&level=2&size=5&tags=a&tags=b&ids=1&gone=g")
    ok.bind_params({"need": {}}, namespace="first")
    exc = collect_errors(lambda: make_request("age=x").bind_params(SCHEMA, on_error="collect"))
    assert "age" in exc.errors
    ok.bind_params(SCHEMA, namespace="second", on_error="collect")
    assert sorted(ok.params) == ["first", "second"]
    assert ok.params["first"] == {"need": "1"} and ok.params["second"] == expected


if __name__ == "__main__":
    main()
    print("future-5: ok")
