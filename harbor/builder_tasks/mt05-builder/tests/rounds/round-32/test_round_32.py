import pytest
from conftest import endpoint

def test_aliases_then_remove_canonical_key():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    assert router.url_for("docs",query=[("q","red"),("query","blue")],query_key_aliases={"q":"query"}) == "/docs?query=red&query=blue"
    assert router.url_for("docs",query={"q":"red"},query_key_aliases={"q":"query"},remove_query={"query"}) == "/docs"
    with pytest.raises(ValueError): router.url_for("docs",query_key_aliases={"a":"b","b":"a"})
