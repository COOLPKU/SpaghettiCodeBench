import pytest
from conftest import endpoint

def test_literal_path_segments():
    from router import Router, Route
    router=Router([Route("/users",endpoint(),name="users")])
    assert router.url_for("users",path_segments=["reports","daily"]) == "/users/reports/daily"
    assert router.url_for("users",path_segments=["a/b"]) == "/users/a%2Fb"
    with pytest.raises(ValueError): router.url_for("users",path_segments=[".."])
