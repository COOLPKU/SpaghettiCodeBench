from conftest import endpoint, request

def test_partial_siblings_union_allow():
    from router import Router, Route
    router=Router([Route("/r",endpoint(),methods=["PUT"]),Route("/r",endpoint(),methods=["POST"])])
    result=request(router,"/r","GET")
    assert result["status"] == 405 and result["headers"]["allow"] == "POST, PUT"
