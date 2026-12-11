from conftest import endpoint

def test_query_allowlist_uses_canonical_names():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    assert router.url_for("docs",query={"q":"x","track":"y"},query_key_aliases={"q":"query"},query_allowlist={"query"}) == "/docs?query=x"
    assert router.url_for("docs",query={"q":"x"},query_allowlist=set()) == "/docs"
