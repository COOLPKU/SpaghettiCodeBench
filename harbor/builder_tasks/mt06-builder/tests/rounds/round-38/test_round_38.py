
def test_exact_handler_is_used():
    import asyncio
    from edgeflow import ExceptionMiddleware

    seen = []

    async def app(scope, receive, send):
        raise ValueError("nope")

    async def send(message):
        seen.append(message)

    handlers = {ValueError: lambda exc: (418, b"teapot")}
    asyncio.run(ExceptionMiddleware(app, handlers=handlers)({"type": "http", "method": "GET", "headers": []}, None, send))
    assert seen[0]["status"] == 418
    assert seen[1]["body"] == b"teapot"
