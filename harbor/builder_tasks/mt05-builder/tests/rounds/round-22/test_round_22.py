from conftest import endpoint

def test_fragment_after_query():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    assert router.url_for("docs",query={"q":"x"},fragment="top") == "/docs?q=x#top"
    assert router.url_for("docs",fragment="") == "/docs"
