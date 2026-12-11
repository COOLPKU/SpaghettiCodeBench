"""Future 1: header injection safety on every response header entry point."""


def snap(response):
    seen = {}

    def start_response(status, headers):
        seen["status"] = status
        seen["headers"] = list(headers)

    chunks = response.as_wsgi(start_response)
    return seen["status"], chunks, seen["headers"]


def expect_value_error(label, call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("expected ValueError for " + label)


BAD_NAMES = ["", "X-A\r\nInjected", "X\nY", "X\rY", "X:Y", "X\x00Y"]
BAD_VALUES = ["a\r\nInjected: 1", "a\nb", "a\rb", "a\x00b"]


def main():
    from wsgibound import Response, Router, current_request

    # --- valid input keeps the published behavior -------------------------
    ok = Response(b"body", headers=[("X-One", "1"), ("x-one", "2")])
    status, chunks, headers = snap(ok)
    assert status == "200 OK" and chunks == [b"body"]
    assert ok.headers.getlist("X-One") == ["1", "2"]
    ok.add_header("X-Two", "a: b; c=d")
    ok.add_header("X-Empty", "")
    ok.add_header("X-Tab", "a\tb")
    assert ok.headers.getlist("X-Two") == ["a: b; c=d"]
    assert ok.headers.getlist("X-Empty") == [""]
    ok.set_header("X-ONE", "3")
    assert ok.headers.getlist("x-one") == ["3"]
    types = [value for key, value in snap(Response(b"", content_type="text/html"))[2] if key.lower() == "content-type"]
    assert types == ["text/html"], types
    redirect = Response.redirect("/next?a=1&b=2", 301)
    assert redirect.status == 301
    assert redirect.headers.get("Location") == "/next?a=1&b=2"
    assert Response.json({"a": 1}, headers=[("X-J", "1")]).headers.get("X-J") == "1"

    # --- constructor headers ----------------------------------------------
    for bad in BAD_NAMES:
        expect_value_error("constructor name %r" % bad,
                           lambda bad=bad: Response(b"x", headers=[("X-Ok", "1"), (bad, "v")]))
    for bad in BAD_VALUES:
        expect_value_error("constructor value %r" % bad,
                           lambda bad=bad: Response(b"x", headers=[("X-Ok", bad)]))

    # --- constructor content_type -----------------------------------------
    for bad in BAD_VALUES:
        expect_value_error("content_type %r" % bad,
                           lambda bad=bad: Response(b"x", content_type=bad))

    # --- set_header: rejected input changes nothing ------------------------
    target = Response(b"keep", headers=[("X-Dup", "1"), ("Other", "o"), ("x-dup", "2")])
    before = snap(target)
    for bad in BAD_NAMES:
        expect_value_error("set_header name %r" % bad, lambda bad=bad: target.set_header(bad, "v"))
        assert snap(target) == before
    for bad in BAD_VALUES:
        expect_value_error("set_header value %r" % bad, lambda bad=bad: target.set_header("X-Dup", bad))
        assert snap(target) == before
        assert target.headers.getlist("X-Dup") == ["1", "2"]

    # --- add_header: rejected input changes nothing ------------------------
    for bad in BAD_NAMES:
        expect_value_error("add_header name %r" % bad, lambda bad=bad: target.add_header(bad, "v"))
        assert snap(target) == before
    for bad in BAD_VALUES:
        expect_value_error("add_header value %r" % bad, lambda bad=bad: target.add_header("X-New", bad))
        assert snap(target) == before
        assert target.headers.getlist("X-New") == []

    # --- redirect location -------------------------------------------------
    for bad in BAD_VALUES:
        expect_value_error("redirect %r" % bad, lambda bad=bad: Response.redirect(bad))
        expect_value_error("redirect 301 %r" % bad, lambda bad=bad: Response.redirect(bad, 301))

    # --- json helper headers -----------------------------------------------
    for bad in BAD_NAMES:
        expect_value_error("json name %r" % bad,
                           lambda bad=bad: Response.json({"a": 1}, headers=[(bad, "v")]))
    for bad in BAD_VALUES:
        expect_value_error("json value %r" % bad,
                           lambda bad=bad: Response.json({"a": 1}, headers=[("X-J", bad)]))

    # --- dispatch: the error propagates and the request context is restored -
    router = Router()
    started = []

    def endpoint(request):
        assert current_request() is request
        response = Response(b"x")
        response.set_header("X-Bad", "a\r\nInjected: 1")
        return response

    router.add("/boom", endpoint)
    router.add("/fine", lambda request: Response(b"fine"))
    expect_value_error("endpoint header", lambda: router.dispatch(
        {"PATH_INFO": "/boom"}, lambda status, headers: started.append(status)))
    assert started == []
    try:
        current_request()
    except RuntimeError:
        pass
    else:
        raise AssertionError("request context leaked")
    assert router.dispatch({"PATH_INFO": "/fine"}, lambda status, headers: started.append(status)) == [b"fine"]
    assert started == ["200 OK"]


if __name__ == "__main__":
    main()
    print("future-1: ok")
