
def test_header_values_are_trimmed():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"x-pad", b"  value  ")]})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app)({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == [(b"x-pad", b"value")]


def test_added_header_value_is_trimmed():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app, additions=[("x-pad", " yes ")])({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == [(b"x-pad", b"yes")]
