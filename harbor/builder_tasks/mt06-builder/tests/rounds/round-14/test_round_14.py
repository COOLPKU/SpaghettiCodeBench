
def test_preflight_validates_requested_headers():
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
        "headers": [
            (b"origin", b"http://ok.example"),
            (b"access-control-request-method", b"GET"),
            (b"access-control-request-headers", b"X-Token"),
        ],
    }
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"], methods=["GET"], headers=["X-Token"])(scope, None, send))
    assert seen[0]["status"] == 204
    assert (b"access-control-allow-headers", b"x-token") in seen[0]["headers"]
