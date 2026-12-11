import pytest
from conftest import endpoint

def test_safe_path_prefix():
    from router import Router, Route
    router=Router([Route("/users",endpoint(),name="users")])
    assert router.url_for("users",path_prefix="/api/v1") == "/api/v1/users"
    with pytest.raises(ValueError): router.url_for("users",path_prefix="/%2e%2e/admin")
