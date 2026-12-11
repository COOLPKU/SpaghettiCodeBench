
def test_unhandled_exception_propagates():
    import asyncio
    import pytest
    from edgeflow import ExceptionMiddleware

    seen = []

    async def app(scope, receive, send):
        raise KeyError("missing")

    async def send(message):
        seen.append(message)

    with pytest.raises(KeyError):
        asyncio.run(ExceptionMiddleware(app, handlers={ValueError: lambda exc: (418, b"teapot")})({"type": "http", "method": "GET", "headers": []}, None, send))
    assert seen == []
