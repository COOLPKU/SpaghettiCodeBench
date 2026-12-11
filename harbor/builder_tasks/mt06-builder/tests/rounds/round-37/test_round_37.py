
def test_body_limit_error_becomes_payload_too_large():
    import asyncio
    from edgeflow import BodyTooLarge, ExceptionMiddleware

    seen = []

    async def app(scope, receive, send):
        raise BodyTooLarge(5)

    async def send(message):
        seen.append(message)

    asyncio.run(ExceptionMiddleware(app)({"type": "http", "method": "POST", "headers": []}, None, send))
    body = b"request body too large"
    assert seen[0]["status"] == 413
    assert (b"content-length", str(len(body)).encode("latin1")) in seen[0]["headers"]
    assert seen[1]["body"] == body
