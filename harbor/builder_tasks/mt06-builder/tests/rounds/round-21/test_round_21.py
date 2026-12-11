
def test_large_gzip_response_is_compressed():
    import asyncio
    import gzip
    from edgeflow import GZipMiddleware

    payload = b"x" * 1000
    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 201, "headers": [(b"content-length", b"1000")]})
        await send({"type": "http.response.body", "body": payload})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "headers": [(b"accept-encoding", b"gzip")]}
    asyncio.run(GZipMiddleware(app)(scope, None, send))
    assert seen[0]["status"] == 201
    assert (b"content-encoding", b"gzip") in seen[0]["headers"]
    assert seen[-1]["body"] != payload
    assert gzip.decompress(seen[-1]["body"]) == payload
    assert seen[-1]["more_body"] is False
