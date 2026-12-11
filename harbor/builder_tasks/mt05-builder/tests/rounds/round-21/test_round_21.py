from conftest import endpoint

def test_repeated_query_values():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    assert router.url_for("docs",query=[("tag","a"),("tag","b")]) == "/docs?tag=a&tag=b"
    assert router.url_for("docs",query={"tag":["a","b"]}) == "/docs?tag=a&tag=b"
