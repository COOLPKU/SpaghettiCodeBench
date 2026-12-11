from conftest import endpoint

def test_scalar_query_encoding_order_and_omission():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    assert router.url_for("docs",query={"q":"red blue","page":2,"skip":None,"empty":""}) == "/docs?q=red+blue&page=2&empty="
