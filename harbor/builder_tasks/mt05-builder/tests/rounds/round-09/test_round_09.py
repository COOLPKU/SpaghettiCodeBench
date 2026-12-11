from conftest import endpoint, request

def test_head_dispatches_but_suppresses_body():
    from router import Router, Route
    calls=[]
    async def ep(scope,receive,send): calls.append(scope["method"]); await endpoint(b"payload",headers=[(b"content-type",b"text/plain")])(scope,receive,send)
    result=request(Router([Route("/r",ep,methods=["GET"])]),"/r","HEAD")
    assert result["status"] == 200 and result["body"] == b"" and calls == ["HEAD"]
