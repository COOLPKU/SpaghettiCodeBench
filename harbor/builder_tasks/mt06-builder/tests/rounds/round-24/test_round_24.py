
def test_content_type_survives_compression():
    import asyncio
    from edgeflow import GZipMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"text/plain"), (b"content-length", b"1000")]})
        await send({"type": "http.response.body", "body": b"z" * 1000})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "headers": [(b"accept-encoding", b"gzip")]}
    asyncio.run(GZipMiddleware(app)(scope, None, send))
    assert (b"content-type", b"text/plain") in seen[0]["headers"]
    assert (b"content-encoding", b"gzip") in seen[0]["headers"]
    assert b"1000" not in [value for name, value in seen[0]["headers"] if name == b"content-length"]
