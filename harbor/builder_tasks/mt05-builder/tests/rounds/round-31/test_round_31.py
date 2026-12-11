from conftest import endpoint

def test_remove_query_key():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    assert router.url_for("docs",query=[("utm","x"),("page","2"),("utm","y")],remove_query={"utm"}) == "/docs?page=2"
