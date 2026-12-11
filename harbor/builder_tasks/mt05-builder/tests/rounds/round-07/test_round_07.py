import pytest
from conftest import endpoint, request

def test_method_mismatch_and_allowed_dispatch():
    from router import Router, Route
    calls=[]
    async def ep(scope,receive,send): calls.append(scope["method"]); await endpoint()(scope,receive,send)
    router=Router([Route("/resource",ep,methods=["POST"])])
    denied=request(router,"/resource","GET")
    assert denied["status"] == 405 and denied["headers"]["allow"] == "POST" and calls == []
    assert request(router,"/resource","POST")["status"] == 200 and calls == ["POST"]
