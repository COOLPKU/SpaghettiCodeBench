from conftest import endpoint

def test_batch_query_overlay_is_overridden_per_entry():
    from router import Router, Route
    router=Router([Route("/a",endpoint(),name="a"),Route("/b",endpoint(),name="b")])
    assert router.url_batch([{"name":"a"},{"name":"b","query":{"tenant":"own"}}],query_overlay={"tenant":"shared"}) == ["/a?tenant=shared","/b?tenant=own"]
