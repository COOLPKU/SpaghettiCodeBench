from conftest import endpoint

def test_batch_url_order_and_prefix_override():
    from router import Router, Route
    router=Router([Route("/a",endpoint(),name="a"),Route("/b",endpoint(),name="b")])
    assert router.url_batch([{"name":"a"},{"name":"b","path_prefix":"/v2"}],path_default="/api") == ["/api/a","/v2/b"]
