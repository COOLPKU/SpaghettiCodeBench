import pytest
from conftest import endpoint

def test_named_static_url_and_unknown_name():
    from router import Router, Route, NoMatchFound
    router=Router([Route("/docs",endpoint(),name="docs")])
    assert router.url_for("docs") == "/docs"
    with pytest.raises(NoMatchFound): router.url_for("missing")
