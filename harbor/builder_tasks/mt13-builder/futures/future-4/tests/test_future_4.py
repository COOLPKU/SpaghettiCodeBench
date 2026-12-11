"""Future 4: Router.after_response hooks on every dispatch outcome."""


def run(router, method, path):
    seen = {}

    def start_response(status, headers):
        seen["status"] = status
        seen["headers"] = list(headers)

    chunks = router.dispatch({"REQUEST_METHOD": method, "PATH_INFO": path}, start_response)
    return seen.get("status"), seen.get("headers"), chunks


def field(headers, name):
    return [value for key, value in headers if key.lower() == name.lower()]


def context_clear():
    from wsgibound import current_request

    try:
        current_request()
    except RuntimeError:
        return True
    return False


def main():
    from wsgibound import Response, Router, current_request

    # --- no hooks: published dispatch is unchanged ---------------------------
    plain = Router()
    plain.add("/hello", lambda request: Response("hi"))
    assert run(plain, "GET", "/hello")[::2] == ("200 OK", [b"hi"])
    assert run(plain, "GET", "/nope")[::2] == ("404 Not Found", [b"Not Found"])
    status, headers, chunks = run(plain, "POST", "/hello")
    assert (status, chunks) == ("405 Method Not Allowed", [b"Method Not Allowed"])
    assert field(headers, "Allow") == ["GET"]

    router = Router()
    log = []

    def hello(request):
        log.append("endpoint")
        return Response("hi")

    def boom(request):
        log.append("boom")
        raise KeyError("boom")

    def wrong(request):
        log.append("wrong")
        return "nope"

    router.add("/hello", hello)
    router.add("/boom", boom)
    router.add("/wrong", wrong)

    # --- registration contract -----------------------------------------------
    for bad in (None, 5, "hook"):
        try:
            router.after_response(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("non-callable hook must raise ValueError")

    def first(request, response):
        assert current_request() is request
        log.append(("first", request.method, request.path, response.status))
        response.add_header("X-Order", "first")
        return response

    def second(request, response):
        assert current_request() is request
        log.append(("second", response.status))
        response.add_header("X-Order", "second")
        return response

    assert router.after_response(first) is first
    router.after_response(second)

    # --- matched route: hooks run once each, in order, after the endpoint ----
    del log[:]
    status, headers, chunks = run(router, "GET", "/hello")
    assert (status, chunks) == ("200 OK", [b"hi"])
    assert field(headers, "X-Order") == ["first", "second"]
    assert log == ["endpoint", ("first", "GET", "/hello", 200), ("second", 200)]
    assert context_clear()

    # --- 404 and 405 responses pass through the hooks too --------------------
    del log[:]
    status, headers, chunks = run(router, "GET", "/nope")
    assert (status, chunks) == ("404 Not Found", [b"Not Found"])
    assert field(headers, "X-Order") == ["first", "second"]
    assert log == [("first", "GET", "/nope", 404), ("second", 404)]
    assert context_clear()
    del log[:]
    status, headers, chunks = run(router, "POST", "/hello")
    assert (status, chunks) == ("405 Method Not Allowed", [b"Method Not Allowed"])
    assert field(headers, "Allow") == ["GET"]
    assert field(headers, "X-Order") == ["first", "second"]
    assert log == [("first", "POST", "/hello", 405), ("second", 405)]
    assert context_clear()

    # --- endpoint failures: hooks never run, errors propagate ----------------
    for path, exc_type in (("/boom", KeyError), ("/wrong", TypeError)):
        del log[:]
        started = []
        try:
            router.dispatch({"PATH_INFO": path}, lambda s, h: started.append(s))
        except exc_type:
            pass
        else:
            raise AssertionError("expected " + exc_type.__name__)
        assert started == []
        assert [item for item in log if isinstance(item, tuple)] == []
        assert context_clear()

    # --- a hook may replace the response -------------------------------------
    replace = Router()
    replace.add("/a", lambda request: Response("original"))
    replace.after_response(lambda request, response: Response("replaced", status=201))
    status, headers, chunks = run(replace, "GET", "/a")
    assert (status, chunks) == ("201 Created", [b"replaced"])
    assert field(headers, "Content-Length") == ["8"]
    status, headers, chunks = run(replace, "GET", "/zzz")
    assert (status, chunks) == ("201 Created", [b"replaced"])

    # --- hook errors propagate, start_response is not called, context restored
    for path in ("/hello", "/nope"):
        failing = Router()
        failing.add("/hello", lambda request: Response("hi"))

        def bad_hook(request, response):
            assert current_request() is request
            raise LookupError("hook failed")

        failing.after_response(bad_hook)
        started = []
        try:
            failing.dispatch({"PATH_INFO": path}, lambda s, h: started.append(s))
        except LookupError:
            pass
        else:
            raise AssertionError("hook error must propagate unchanged")
        assert started == []
        assert context_clear()

    # --- a hook must return Response ------------------------------------------
    for path in ("/hello", "/nope"):
        broken = Router()
        broken.add("/hello", lambda request: Response("hi"))
        broken.after_response(lambda request, response: None)
        started = []
        try:
            broken.dispatch({"PATH_INFO": path}, lambda s, h: started.append(s))
        except TypeError:
            pass
        else:
            raise AssertionError("expected TypeError")
        assert started == []
        assert context_clear()

    # --- nested dispatch from a hook restores the outer context ---------------
    inner = Router()
    inner.add("/in", lambda request: Response(current_request().path))
    outer = Router()
    outer.add("/out", lambda request: Response("out"))
    snapshots = []

    def nesting(request, response):
        before = current_request()
        status, headers, chunks = run(inner, "GET", "/in")
        snapshots.append((before is request, current_request() is request, chunks))
        return response

    outer.after_response(nesting)
    run(outer, "GET", "/out")
    run(outer, "GET", "/gone")
    assert snapshots == [(True, True, [b"/in"]), (True, True, [b"/in"])]
    assert context_clear()

    # --- hooks belong to their router; later registrations apply later --------
    assert field(run(plain, "GET", "/hello")[1], "X-Order") == []
    late = Router()
    late.add("/x", lambda request: Response("x"))
    assert field(run(late, "GET", "/x")[1], "X-Late") == []

    def stamp(request, response):
        response.set_header("X-Late", "1")
        return response

    late.after_response(stamp)
    assert field(run(late, "GET", "/x")[1], "X-Late") == ["1"]
    assert field(run(late, "GET", "/missing")[1], "X-Late") == ["1"]


if __name__ == "__main__":
    main()
    print("future-4: ok")
