import pytest
from conftest import endpoint

def test_integer_url_generation():
    from router import Router, Route, NoMatchFound
    router=Router([Route("/items/{id:int}",endpoint(),name="item")])
    assert router.url_for("item",id=12) == "/items/12"
    with pytest.raises(NoMatchFound): router.url_for("item",id="x")
