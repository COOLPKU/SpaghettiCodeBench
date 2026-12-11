import pytest
from conftest import endpoint

def test_repeated_value_order_is_local():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    query=[("first","z"),("tag","b"),("second","x"),("tag","a")]
    assert router.url_for("docs",query=query) == "/docs?first=z&tag=b&second=x&tag=a"
    assert router.url_for("docs",query=query,query_value_order="sorted") == "/docs?first=z&tag=a&second=x&tag=b"
    with pytest.raises(ValueError): router.url_for("docs",query_value_order="unknown")
