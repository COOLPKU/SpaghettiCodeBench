
def test_already_encoded_response_is_not_compressed():
    import asyncio
    from edgeflow import GZipMiddleware

    payload = b"z" * 1000
    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-encoding", b"br"), (b"content-length", b"1000")]})
        await send({"type": "http.response.body", "body": payload})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "headers": [(b"accept-encoding", b"gzip")]}
    asyncio.run(GZipMiddleware(app)(scope, None, send))
    encodings = [value for name, value in seen[0]["headers"] if name == b"content-encoding"]
    assert encodings == [b"br"]
    assert seen[-1]["body"] == payload
