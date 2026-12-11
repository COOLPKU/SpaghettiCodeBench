from conftest import endpoint

def test_route_name_and_order_are_public_metadata():
    from router import Route, Router
    a=Route("/a", endpoint(), name="a"); b=Route("/b", endpoint())
    router=Router([a,b])
    assert a.name == "a" and b.name in (None, "") and router.routes == [a,b]
