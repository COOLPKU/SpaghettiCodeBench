
def test_non_http_exception_is_not_converted():
    import asyncio
    import pytest
    from edgeflow import ExceptionMiddleware

    seen = []

    async def app(scope, receive, send):
        raise ValueError("lifespan")

    async def send(message):
        seen.append(message)

    with pytest.raises(ValueError):
        asyncio.run(ExceptionMiddleware(app)({"type": "lifespan"}, None, send))
    assert seen == []
