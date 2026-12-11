import pytest
from conftest import endpoint

def test_query_duplicate_policies():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")]); pairs=[("tag","a"),("tag","b")]
    assert router.url_for("docs",query=pairs) == "/docs?tag=a&tag=b"
    assert router.url_for("docs",query=pairs,query_policy="first") == "/docs?tag=a"
    assert router.url_for("docs",query=pairs,query_policy="last") == "/docs?tag=b"
    with pytest.raises(ValueError): router.url_for("docs",query_policy="other")
