
def test_request_header_is_added():
    import asyncio
    from edgeflow import HeadersMiddleware

    captured = {}

    async def app(scope, receive, send):
        captured["headers"] = list(scope["headers"])

    async def send(message):
        pass

    original = [(b"x-orig", b"1")]
    scope = {"type": "http", "headers": original}
    asyncio.run(HeadersMiddleware(app, request_additions=[("X-Trace", "abc")])(scope, None, send))
    assert captured["headers"] == [(b"x-orig", b"1"), (b"x-trace", b"abc")]
    assert scope["headers"] == original
