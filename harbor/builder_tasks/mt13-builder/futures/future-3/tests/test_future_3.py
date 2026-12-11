"""Future 3: blank_as_missing across getters, schemas, partial presence and binding."""
import io
import json


def make_request(query="", form=None, cookie=None, headers=None, json_body=None):
    from wsgibound import Request

    environ = {"REQUEST_METHOD": "POST", "PATH_INFO": "/", "QUERY_STRING": query}
    body = None
    if form is not None:
        body = form.encode("utf-8")
        environ["CONTENT_TYPE"] = "application/x-www-form-urlencoded"
    elif json_body is not None:
        body = json.dumps(json_body).encode("utf-8")
        environ["CONTENT_TYPE"] = "application/json"
    if body is not None:
        environ["CONTENT_LENGTH"] = str(len(body))
        environ["wsgi.input"] = io.BytesIO(body)
    if cookie is not None:
        environ["HTTP_COOKIE"] = cookie
    for name, value in (headers or {}).items():
        environ["HTTP_" + name.upper().replace("-", "_")] = value
    return Request(environ)


def raises(exc_type, call):
    try:
        call()
    except exc_type:
        return True
    return False


def main():
    from wsgibound import BadRequest

    # --- default behavior unchanged: a blank string is a present value ------
    request = make_request("a=&b=2")
    assert request.get_param("a", "d") == ""
    assert request.get_param("a", "d", blank_as_missing=False) == ""
    assert request.get_param("a", "d", required=True) == ""
    assert request.get_param_list("a", ["d"]) == [""]

    # --- scalar getter, every source ---------------------------------------
    cases = [
        ("query", make_request("a=&b=2"), {}),
        ("form", make_request(form="a=&b=2"), {}),
        ("cookie", make_request(cookie="a=; b=2"), {}),
        ("header", make_request(headers={"A": ""}), {}),
        ("json", make_request(json_body={"a": "", "b": 2}), {}),
    ]
    for source, req, _ in cases:
        assert req.get_param("a", "dflt", source=source, blank_as_missing=True) == "dflt", source
        if source != "header":  # header lists never carried empty fields
            assert req.get_param("a", "dflt", source=source) == "", source
        assert raises(BadRequest, lambda: req.get_param("a", source=source, required=True,
                                                         blank_as_missing=True)), source
        assert req.get_param("zzz", "dflt", source=source, blank_as_missing=True) == "dflt"

    # a non-blank value is untouched; the first non-blank value is selected
    request = make_request("a=&a=2&a=3&n=0")
    assert request.get_param("a", blank_as_missing=True) == "2"
    assert request.get_param("n", blank_as_missing=True, type=int) == 0
    assert request.get_param("a") == ""

    # blank values do not stop alias and source fallbacks
    request = make_request("p=&alt=x", form="p=f")
    assert request.get_param("p", aliases=("alt",), blank_as_missing=True) == "x"
    assert request.get_param("p", aliases=("alt",)) == ""
    assert request.get_param("p", source=("query", "form"), blank_as_missing=True) == "f"
    assert request.get_param("p", source=("query", "form")) == ""

    # blank values never reach converters or validators
    seen = []

    def spy(value):
        seen.append(value)
        return int(value)

    request = make_request("n=&m=4")
    assert request.get_param("n", 9, type=spy, blank_as_missing=True) == 9
    assert request.get_param("m", 9, type=spy, blank_as_missing=True) == 4
    assert seen == ["4"]

    # --- list getter ---------------------------------------------------------
    request = make_request("a=&a=1&a=&a=2&e=&f=")
    assert request.get_param_list("a", blank_as_missing=True) == ["1", "2"]
    assert request.get_param_list("a") == ["", "1", "", "2"]
    assert request.get_param_list("e", ["d"], blank_as_missing=True) == ["d"]
    assert raises(BadRequest, lambda: request.get_param_list("e", required=True, blank_as_missing=True))
    # an all-blank list is absent, so cardinality bounds are not applied
    assert request.get_param_list("f", ["d"], min_items=2, blank_as_missing=True) == ["d"]
    assert raises(BadRequest, lambda: request.get_param_list("a", min_items=3, blank_as_missing=True))
    assert request.get_param_list("a", type=int, blank_as_missing=True) == [1, 2]
    # filtering happens before separator splitting
    request = make_request("s=%2C&t=")
    assert request.get_param_list("s", separator=",", blank_as_missing=True) == ["", ""]
    assert request.get_param_list("t", ["d"], separator=",", blank_as_missing=True) == ["d"]
    request = make_request(json_body={"j": ["", "x", ""], "k": [""]})
    assert request.get_param_list("j", source="json", blank_as_missing=True) == ["x"]
    assert request.get_param_list("k", ["d"], source="json", blank_as_missing=True) == ["d"]
    request = make_request(cookie="c=; c=1")
    assert request.get_param_list("c", source="cookie", blank_as_missing=True) == ["1"]

    # --- configuration errors, even for absent parameters --------------------
    request = make_request("a=1")
    for bad in (1, 0, "yes", []):
        assert raises(ValueError, lambda bad=bad: request.get_param("zzz", blank_as_missing=bad))
        assert raises(ValueError, lambda bad=bad: request.get_param_list("zzz", blank_as_missing=bad))
        assert raises(ValueError, lambda bad=bad: request.get_params({"zzz": {"blank_as_missing": bad}}))
        assert raises(ValueError, lambda bad=bad: request.get_params(
            {"zzz": {"many": True, "blank_as_missing": bad}}))

    # --- schema extraction ----------------------------------------------------
    schema = {
        "name": {"default": "anon", "blank_as_missing": True},
        "age": {"type": int, "default": 18, "blank_as_missing": True},
        "tags": {"many": True, "default": [], "blank_as_missing": True},
        "kept": {"default": "k"},
        "need": {"required": True, "blank_as_missing": True},
    }
    request = make_request("name=&age=&tags=&tags=x&tags=&kept=&need=7")
    expected = {"name": "anon", "age": 18, "tags": ["x"], "kept": "", "need": "7"}
    assert request.get_params(schema) == expected
    assert list(request.get_params(schema)) == list(schema)
    assert request.get_params({"name": {"default": "anon"}}) == {"name": ""}
    request = make_request("need=")
    assert raises(BadRequest, lambda: request.get_params(schema))
    request = make_request("need=&name=")
    assert request.get_params(schema, partial=True) == {}
    assert request.get_params({"need": {"required": True}}, partial=True) == {"need": ""}

    # --- schema aliases and sources honor blank filtering ---------------------
    request = make_request("old=&new=v", form="old=f")
    got = request.get_params({"old": {"source": ("query", "form"), "aliases": ("new",),
                                      "blank_as_missing": True}})
    assert got == {"old": "v"}
    got = request.get_params({"old": {"source": ("query", "form"), "aliases": ("new",)}})
    assert got == {"old": ""}

    # --- unknown-key rejection still treats blank keys as present -------------
    request = make_request("a=&extra=")
    assert raises(BadRequest, lambda: request.get_params(
        {"a": {"blank_as_missing": True}}, unknown="raise"))
    request = make_request("a=&b=")
    assert request.get_params({"a": {"default": "d", "blank_as_missing": True},
                               "b": {"default": "e", "blank_as_missing": True}},
                              unknown="raise") == {"a": "d", "b": "e"}

    # --- partial presence agrees with extraction -------------------------------
    request = make_request("a=&b=1&c=")
    got = request.get_params({"a": {"blank_as_missing": True, "required": True},
                              "b": {"blank_as_missing": True},
                              "c": {"blank_as_missing": False}}, partial=True)
    assert got == {"b": "1", "c": ""}
    assert list(got) == ["b", "c"]
    # a present but invalid value still fails under partial
    request = make_request("n=zz&m=")
    assert raises(BadRequest, lambda: request.get_params(
        {"n": {"type": int, "required": True, "blank_as_missing": True},
         "m": {"blank_as_missing": True}}, partial=True))

    # --- binding ---------------------------------------------------------------
    request = make_request("a=&b=2")
    bound = request.bind_params({"a": {"default": "dd", "blank_as_missing": True}, "b": {}})
    assert bound == {"a": "dd", "b": "2"} and request.params == bound
    second = request.bind_params({"b": {"blank_as_missing": True}}, namespace="second")
    assert request.params == {"a": "dd", "b": "2", "second": {"b": "2"}}
    assert second == {"b": "2"}
    before = dict(request.params)
    assert raises(BadRequest, lambda: request.bind_params(
        {"a": {"required": True, "blank_as_missing": True}}, namespace="third"))
    assert request.params == before
    assert request.bind_params({"a": {"blank_as_missing": True}}, partial=True, namespace="p") == {}
    assert request.params["p"] == {}


if __name__ == "__main__":
    main()
    print("future-3: ok")
