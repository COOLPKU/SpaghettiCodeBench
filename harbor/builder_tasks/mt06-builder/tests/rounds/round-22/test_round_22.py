
def test_oversized_response_body_is_rejected():
    import asyncio
    import pytest
    from edgeflow import GZipMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"y" * 200})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "headers": [(b"accept-encoding", b"gzip")]}
    with pytest.raises(ValueError, match="exceeds maximum_size"):
        asyncio.run(GZipMiddleware(app, maximum_size=100)(scope, None, send))
    assert seen == []
