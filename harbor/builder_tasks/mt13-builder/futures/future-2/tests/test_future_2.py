"""Future 2: implicit HEAD support across every dispatch outcome."""


def run(router, method, path, query=""):
    seen = {}

    def start_response(status, headers):
        seen["status"] = status
        seen["headers"] = list(headers)

    environ = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query}
    chunks = router.dispatch(environ, start_response)
    return seen["status"], seen["headers"], chunks


def field(headers, name):
    return [value for key, value in headers if key.lower() == name.lower()]


def main():
    from wsgibound import Response, Router, current_request

    calls = []

    def hello(request):
        calls.append((request.method, request.path))
        assert current_request() is request
        return Response("hello world", headers=[("X-Mark", "m")])

    def explicit_head(request):
        calls.append(("explicit", request.method))
        return Response(b"", headers=[("X-Explicit", "yes")])

    def post_only(request):
        return Response(b"posted", status=201)

    router = Router()
    router.add("/hello", hello)                                   # GET only
    router.add("/both", hello, methods=("post", "GET"))           # POST then GET
    router.add("/multi", hello, methods=("GET",))
    router.add("/multi", post_only, methods=("POST",))
    router.add("/explicit", hello, methods=("GET",))
    router.add("/explicit", explicit_head, methods=("HEAD",))
    router.add("/post", post_only, methods=("POST",))
    router.add("/redirect", lambda request: Response.redirect("/hello", 301))

    # --- published GET behavior is unchanged -------------------------------
    status, headers, chunks = run(router, "GET", "/hello")
    assert (status, chunks) == ("200 OK", [b"hello world"])
    assert field(headers, "Content-Length") == ["11"]
    assert field(headers, "X-Mark") == ["m"]
    status, headers, chunks = run(router, "GET", "/missing")
    assert (status, chunks) == ("404 Not Found", [b"Not Found"])
    assert field(headers, "Allow") == []

    # --- HEAD on a GET route: same status/headers, empty body --------------
    del calls[:]
    status, headers, chunks = run(router, "HEAD", "/hello")
    assert status == "200 OK"
    assert chunks == [b""]
    assert field(headers, "Content-Length") == ["11"]
    assert field(headers, "X-Mark") == ["m"]
    assert field(headers, "Content-Type") == ["text/plain; charset=utf-8"]
    assert calls == [("HEAD", "/hello")]
    for method in ("head", "Head"):
        assert run(router, method, "/hello")[2] == [b""]

    status, headers, chunks = run(router, "HEAD", "/both")
    assert status == "200 OK" and chunks == [b""]
    assert field(headers, "Content-Length") == ["11"]
    status, headers, chunks = run(router, "HEAD", "/multi")
    assert status == "200 OK" and chunks == [b""]
    assert field(headers, "Content-Length") == ["11"]

    # --- an endpoint redirect keeps its headers, body stays empty ----------
    status, headers, chunks = run(router, "HEAD", "/redirect")
    assert status == "301 Moved Permanently" and chunks == [b""]
    assert field(headers, "Location") == ["/hello"]
    assert field(headers, "Content-Length") == ["0"]

    # --- explicit HEAD route wins over implicit GET ------------------------
    del calls[:]
    status, headers, chunks = run(router, "HEAD", "/explicit")
    assert status == "200 OK" and chunks == [b""]
    assert field(headers, "X-Explicit") == ["yes"]
    assert field(headers, "X-Mark") == []
    assert calls == [("explicit", "HEAD")]
    assert run(router, "GET", "/explicit")[2] == [b"hello world"]

    # --- 404 for HEAD: real status and Content-Length, empty body ----------
    status, headers, chunks = run(router, "HEAD", "/missing")
    assert status == "404 Not Found" and chunks == [b""]
    assert field(headers, "Content-Length") == ["9"]

    # --- 405: Allow still lists only the declared methods ------------------
    status, headers, chunks = run(router, "HEAD", "/post")
    assert status == "405 Method Not Allowed" and chunks == [b""]
    assert field(headers, "Allow") == ["POST"]
    assert field(headers, "Content-Length") == ["18"]
    status, headers, chunks = run(router, "DELETE", "/hello")
    assert status == "405 Method Not Allowed" and chunks == [b"Method Not Allowed"]
    assert field(headers, "Allow") == ["GET"]
    assert field(run(router, "DELETE", "/both")[1], "Allow") == ["POST, GET"]
    assert field(run(router, "DELETE", "/multi")[1], "Allow") == ["GET, POST"]
    assert field(run(router, "DELETE", "/explicit")[1], "Allow") == ["GET, HEAD"]
    assert field(run(router, "PUT", "/post")[1], "Allow") == ["POST"]

    # --- request context and error contracts hold for HEAD -----------------
    def boom(request):
        raise KeyError("boom")

    def wrong(request):
        return "not a response"

    router.add("/boom", boom)
    router.add("/wrong", wrong)
    started = []
    for method in ("GET", "HEAD"):
        try:
            router.dispatch({"REQUEST_METHOD": method, "PATH_INFO": "/boom"},
                            lambda s, h: started.append(s))
        except KeyError:
            pass
        else:
            raise AssertionError("endpoint error must propagate")
        try:
            router.dispatch({"REQUEST_METHOD": method, "PATH_INFO": "/wrong"},
                            lambda s, h: started.append(s))
        except TypeError:
            pass
        else:
            raise AssertionError("non-Response must raise TypeError")
        try:
            current_request()
        except RuntimeError:
            pass
        else:
            raise AssertionError("request context leaked")
    assert started == []

    # --- start_response is called once for a HEAD dispatch -----------------
    count = []
    router.dispatch({"REQUEST_METHOD": "HEAD", "PATH_INFO": "/hello"}, lambda s, h: count.append(s))
    assert count == ["200 OK"]


if __name__ == "__main__":
    main()
    print("future-2: ok")
