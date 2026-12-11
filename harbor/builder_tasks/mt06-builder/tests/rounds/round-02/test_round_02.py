
def test_named_response_header_is_removed():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"X-Drop", b"1"), (b"x-keep", b"2")]})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app, removals=["x-drop"])({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == [(b"x-keep", b"2")]


def test_unlisted_header_survives_removal():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"x-keep", b"1")]})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app, removals=["x-other"])({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == [(b"x-keep", b"1")]
