import pytest
from conftest import endpoint

def test_named_parameter_url():
    from router import Router, Route, NoMatchFound
    router=Router([Route("/users/{user_id}",endpoint(),name="user")])
    assert router.url_for("user",user_id="a7") == "/users/a7"
    with pytest.raises(NoMatchFound): router.url_for("user")
    with pytest.raises(NoMatchFound): router.url_for("user",user_id="a7",extra="x")
