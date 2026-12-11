import pytest
from conftest import endpoint

def test_explicit_base_url_precedes_scope():
    from router import Router, Route
    router=Router([Route("/docs",endpoint(),name="docs")])
    assert router.url_for("docs",base_url="https://api.test/root",request_scope={"scheme":"http","server":("other",80)}) == "https://api.test/root/docs"
    with pytest.raises(ValueError): router.url_for("docs",base_url="/relative")
