
def test_preflight_is_answered_without_calling_app():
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
        "headers": [(b"origin", b"http://ok.example"), (b"access-control-request-method", b"GET")],
    }
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"], methods=["GET", "POST"])(scope, None, send))
    assert called == []
    assert seen[0]["status"] == 204
    assert (b"access-control-allow-methods", b"GET, POST") in seen[0]["headers"]
    assert seen[1]["body"] == b""
