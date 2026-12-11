from conftest import endpoint

def test_query_defaults_append_and_suppress():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    assert router.url_for("docs",query={"page":2},query_defaults=[("lang","en")]) == "/docs?page=2&lang=en"
    assert router.url_for("docs",query={"lang":"fr"},query_defaults=[("lang","en")]) == "/docs?lang=fr"
