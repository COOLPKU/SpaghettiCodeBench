
def test_preflight_rejects_disallowed_method():
    import asyncio
    from edgeflow import CORSMiddleware

    called = []
    seen = []

    async def app(scope, receive, send):
        called.append(True)

    async def send(message):
        seen.append(message)

    scope = {
        "type": "http",
        "method": "OPTIONS",
        "headers": [(b"origin", b"http://ok.example"), (b"access-control-request-method", b"DELETE")],
    }
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"], methods=["GET"])(scope, None, send))
    assert called == []
    assert seen[0]["status"] == 400
    assert seen[1]["body"] == b""
    assert not [name for name, value in seen[0]["headers"] if name == b"access-control-allow-methods"]


def test_preflight_method_is_case_insensitive():
    import asyncio
    from edgeflow import CORSMiddleware

    seen = []

    async def app(scope, receive, send):
        raise AssertionError("preflight must not reach the app")

    async def send(message):
        seen.append(message)

    scope = {
        "type": "http",
        "method": "OPTIONS",
        "headers": [(b"origin", b"http://ok.example"), (b"access-control-request-method", b"get")],
    }
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"], methods=["GET"])(scope, None, send))
    assert seen[0]["status"] == 204
