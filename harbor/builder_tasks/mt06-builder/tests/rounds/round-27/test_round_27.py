
def test_compression_is_deterministic():
    import asyncio
    from edgeflow import GZipMiddleware

    payload = b"d" * 1000

    async def run():
        seen = []

        async def app(scope, receive, send):
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": payload})

        async def send(message):
            seen.append(message)

        await GZipMiddleware(app)({"type": "http", "headers": [(b"accept-encoding", b"gzip")]}, None, send)
        return seen[-1]["body"]

    first = asyncio.run(run())
    second = asyncio.run(run())
    assert first == second
    assert int.from_bytes(first[4:8], "little") == 0
