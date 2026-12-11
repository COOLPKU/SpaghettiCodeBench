
def test_duplicate_header_is_appended():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"x-tag", b"a")]})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app, append=[("x-tag", "b")])({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == [(b"x-tag", b"a"), (b"x-tag", b"b")]


def test_append_creates_missing_header():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app, append=[("x-extra", "1")])({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == [(b"x-extra", b"1")]
