from conftest import endpoint, request

def test_first_declared_full_match_wins():
    from router import Router, Route
    result=request(Router([Route("/same", endpoint(b"first")), Route("/same", endpoint(b"second"))]), "/same")
    assert result["body"] == b"first"
