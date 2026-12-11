
def test_value_error_becomes_bad_request():
    import asyncio
    from edgeflow import ExceptionMiddleware

    seen = []

    async def app(scope, receive, send):
        raise ValueError("nope")

    async def send(message):
        seen.append(message)

    asyncio.run(ExceptionMiddleware(app)({"type": "http", "method": "GET", "headers": []}, None, send))
    body = b"bad request"
    assert seen[0]["status"] == 400
    assert (b"content-length", str(len(body)).encode("latin1")) in seen[0]["headers"]
    assert seen[1]["body"] == body
