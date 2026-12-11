from conftest import endpoint, request

def test_multiple_normalized_methods_and_duplicate_allow_entries():
    from router import Router, Route
    router=Router([Route("/r", endpoint(), methods=["get","POST","POST"])])
    assert request(router,"/r","GET")["status"] == request(router,"/r","post")["status"] == 200
    allow = [item.strip() for item in request(router,"/r","OPTIONS")["headers"]["allow"].split(",")]
    # R8 requires normalized, de-duplicated declared methods; R9 later requires a
    # GET-declaring route to also advertise HEAD, so HEAD is tolerated but not pinned.
    assert len(allow) == len(set(allow))
    assert set(allow) - {"HEAD"} == {"GET", "POST"}
