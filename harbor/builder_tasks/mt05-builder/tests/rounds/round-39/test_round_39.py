from conftest import endpoint

def test_batch_shares_readonly_request_context():
    from router import Router, Route
    router=Router([Route("/a",endpoint(),name="a"),Route("/b",endpoint(),name="b")])
    scope={"scheme":"https","server":("example.test",443),"query_string":b"lang=en"}
    assert router.url_batch([{"name":"a"},{"name":"b"}],request_scope=scope) == ["https://example.test/a?lang=en","https://example.test/b?lang=en"]
