import pytest
from conftest import endpoint

def test_slash_policy():
    from router import Router, Route
    router=Router([Route("/docs/",endpoint(),name="docs"),Route("/",endpoint(),name="root")])
    assert router.url_for("docs",slash_policy="add") == "/docs/"
    assert router.url_for("docs",slash_policy="strip") == "/docs"
    assert router.url_for("root",slash_policy="strip") == "/"
    with pytest.raises(ValueError): router.url_for("docs",slash_policy="other")
