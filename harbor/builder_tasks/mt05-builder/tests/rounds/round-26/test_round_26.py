from conftest import endpoint

def test_absolute_url_from_scope():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    assert router.url_for("docs",request_scope={"scheme":"https","server":("example.test",443)}) == "https://example.test/docs"
    assert router.url_for("docs",request_scope={"scheme":"http","server":("example.test",8080)}) == "http://example.test:8080/docs"
    assert router.url_for("docs") == "/docs"
