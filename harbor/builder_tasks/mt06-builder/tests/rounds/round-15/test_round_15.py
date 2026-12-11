
def test_unknown_requested_header_is_rejected():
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
            (b"access-control-request-headers", b"x-other"),
        ],
    }
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"], methods=["GET"], headers=["X-Token"])(scope, None, send))
    assert seen[0]["status"] == 400
    assert not [name for name, value in seen[0]["headers"] if name == b"access-control-allow-origin"]


def test_preflight_with_empty_requested_headers_is_allowed():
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
            (b"access-control-request-headers", b""),
        ],
    }
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"], methods=["GET"], headers=["x-token"])(scope, None, send))
    assert seen[0]["status"] == 204
