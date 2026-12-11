from conftest import endpoint

def test_request_query_allowlist_only_filters_inherited_pairs():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    scope={"query_string":b"a=1&b=2"}
    assert router.url_for("docs",request_scope=scope,request_query_allowlist={"a"},query={"b":3}) == "/docs?a=1&b=3"
