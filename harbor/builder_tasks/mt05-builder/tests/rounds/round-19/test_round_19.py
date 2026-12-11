from conftest import endpoint

def test_parameter_is_quoted_as_one_segment():
    from router import Router, Route
    router=Router([Route("/files/{name}",endpoint(),name="file")])
    assert router.url_for("file",name="a/b") == "/files/a%2Fb"
    assert router.url_for("file",name="a b") == "/files/a%20b"
