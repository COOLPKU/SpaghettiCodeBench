"""Evaluator-only integrated acceptance checks for the complete 41-round API."""
from conftest import endpoint, request


def test_dispatch_negotiation_redirect_and_contextual_parameter_scope():
    from router import Router, Route
    seen=[]
    async def show(scope, receive, send):
        seen.append(scope["path_params"])
        await endpoint(b"record")(scope, receive, send)
    router=Router([Route("/records/{record_id:int}",show,name="record",methods=["GET"]),
                   Route("/records/{record_id:int}",endpoint(),methods=["DELETE"])])
    ok=request(router,"/records/17",query_string=b"ignored=true")
    assert ok["status"] == 200 and seen == [{"record_id":17}]
    assert request(router,"/records/17","OPTIONS")["headers"]["allow"] == "DELETE, GET, HEAD"
    assert request(router,"/records/17/","GET",query_string=b"x=1")["status"] == 307
    assert router.url_for("record",record_id=17,query=[("tag","b"),("tag","a")],
                          query_value_order="sorted",path_prefix="/api") == "/api/records/17?tag=a&tag=b"


def test_named_absolute_batch_and_representation_descriptor():
    from router import Router, Route
    router=Router([Route("/users/{user_id}",endpoint(),name="user")])
    scope={"scheme":"https","server":("example.test",443),"query_string":b"lang=en",
           "path_params":{"user_id":"a7"}}
    assert router.url_for("user",request_scope=scope) == "https://example.test/users/a7?lang=en"
    assert router.url_batch([{"name":"user","user_id":"a7"}],request_scope=scope,
                            return_descriptors=True) == [{"name":"user","url":"https://example.test/users/a7?lang=en"}]


def test_all_41_round_contracts_remain_green_at_canonical41():
    # Re-execute every round's observable public check against the final implementation.
    import runpy
    from pathlib import Path
    rounds=Path(__file__).parents[1] / "rounds"
    for number in range(1,42):
        filename=rounds / f"round-{number:02d}" / f"test_round_{number:02d}.py"
        namespace=runpy.run_path(str(filename))
        checks=[value for key,value in namespace.items() if key.startswith("test_") and callable(value)]
        assert checks, f"round {number} has no observable check"
        for check in checks:
            check()
