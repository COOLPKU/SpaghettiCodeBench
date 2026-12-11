
def test_matching_header_value_is_replaced():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"X-Version", b"1")]})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app, replacements=[("x-version", "2")])({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == [(b"x-version", b"2")]


def test_replacement_does_not_create_header():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"x-other", b"1")]})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app, replacements=[("x-version", "2")])({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == [(b"x-other", b"1")]
