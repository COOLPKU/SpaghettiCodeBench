
def test_compressed_length_is_reported():
    import asyncio
    from edgeflow import GZipMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-length", b"1000")]})
        await send({"type": "http.response.body", "body": b"q" * 1000})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "headers": [(b"accept-encoding", b"gzip")]}
    asyncio.run(GZipMiddleware(app)(scope, None, send))
    lengths = [value for name, value in seen[0]["headers"] if name == b"content-length"]
    assert lengths == [str(len(seen[-1]["body"])).encode("latin1")]
