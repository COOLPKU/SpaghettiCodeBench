
def test_response_header_is_added():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app, additions=[("X-Test", "yes")])({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == [(b"x-test", b"yes")]


def test_no_additions_keeps_headers():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app)({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == []
