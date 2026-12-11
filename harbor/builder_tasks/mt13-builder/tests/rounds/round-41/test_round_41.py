def test_request_context_cleanup():
    from wsgibound import Response, Router, current_request
    router = Router()
    seen = []
    def handler(request):
        seen.append(current_request() is request)
        return Response("ok")
    router.add("/one", handler)
    router.dispatch({"PATH_INFO": "/one"}, lambda status, headers: None)
    assert seen == [True]
    try:
        current_request()
    except RuntimeError:
        pass
    else:
        raise AssertionError("context must be cleared after dispatch")
    def failing(request):
        raise ValueError("boom")
    router.add("/fail", failing)
    try:
        router.dispatch({"PATH_INFO": "/fail"}, lambda status, headers: None)
    except ValueError:
        pass
    else:
        raise AssertionError("endpoint errors must propagate")
    try:
        current_request()
    except RuntimeError:
        pass
    else:
        raise AssertionError("context must be cleared after endpoint errors")
    inner = Router()
    inner.add("/inner", lambda request: Response("inner"))
    def outer(request):
        inner.dispatch({"PATH_INFO": "/inner"}, lambda status, headers: None)
        seen.append(current_request() is request)
        return Response("outer")
    router.add("/outer", outer)
    assert router.dispatch({"PATH_INFO": "/outer"}, lambda status, headers: None) == [b"outer"]
    assert seen[-1] is True
