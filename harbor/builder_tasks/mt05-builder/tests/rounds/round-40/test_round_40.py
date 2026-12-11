from conftest import endpoint

def test_batch_descriptors_are_representation_only():
    from router import Router, Route
    router=Router([Route("/a",endpoint(),name="a"),Route("/b",endpoint(),name="b")])
    assert router.url_batch([{"name":"a"},{"name":"b"}],return_descriptors=True) == [{"name":"a","url":"/a"},{"name":"b","url":"/b"}]
