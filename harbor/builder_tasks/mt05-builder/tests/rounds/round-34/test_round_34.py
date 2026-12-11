from conftest import endpoint

def test_query_key_order_preserves_value_order():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    assert router.url_for("docs",query=[("q","1"),("page","a"),("q","2")],query_order=["page","q"]) == "/docs?page=a&q=1&q=2"
