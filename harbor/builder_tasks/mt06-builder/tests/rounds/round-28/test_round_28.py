
def test_client_without_gzip_gets_plain_response():
    import asyncio
    from edgeflow import GZipMiddleware

    payload = b"w" * 1000
    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"text/plain")]})
        await send({"type": "http.response.body", "body": payload})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "headers": [(b"accept-encoding", b"identity")]}
    asyncio.run(GZipMiddleware(app)(scope, None, send))
    assert seen[0]["headers"] == [(b"content-type", b"text/plain")]
    assert seen[1]["body"] == payload


def test_accept_encoding_list_with_gzip_is_compressed():
    import asyncio
    from edgeflow import GZipMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"w" * 1000})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "headers": [(b"accept-encoding", b"deflate, gzip")]}
    asyncio.run(GZipMiddleware(app)(scope, None, send))
    assert (b"content-encoding", b"gzip") in seen[0]["headers"]
