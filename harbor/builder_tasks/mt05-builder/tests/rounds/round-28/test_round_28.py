from conftest import endpoint

def test_request_query_inheritance_and_override():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    scope={"scheme":"http","server":("test.local",80),"query_string":b"a=1&b=2"}
    assert router.url_for("docs",request_scope=scope) == "http://test.local/docs?a=1&b=2"
    assert router.url_for("docs",request_scope=scope,query={"a":3}) == "http://test.local/docs?a=3"
    assert router.url_for("docs",request_scope=scope,query={}) == "http://test.local/docs"
