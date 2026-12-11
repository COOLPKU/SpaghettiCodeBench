
def test_small_response_is_not_compressed():
    import asyncio
    from edgeflow import GZipMiddleware

    payload = b"y" * 50
    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-length", b"50")]})
        await send({"type": "http.response.body", "body": payload})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "headers": [(b"accept-encoding", b"gzip")]}
    asyncio.run(GZipMiddleware(app, minimum_size=100)(scope, None, send))
    assert not [name for name, value in seen[0]["headers"] if name == b"content-encoding"]
    assert seen[-1]["body"] == payload


def test_body_at_minimum_size_is_compressed():
    import asyncio
    from edgeflow import GZipMiddleware

    payload = b"y" * 100
    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": payload})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "headers": [(b"accept-encoding", b"gzip")]}
    asyncio.run(GZipMiddleware(app, minimum_size=100)(scope, None, send))
    assert (b"content-encoding", b"gzip") in seen[0]["headers"]
