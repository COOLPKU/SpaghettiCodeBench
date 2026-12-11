
def test_addition_skips_existing_name():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"x-test", b"server")]})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app, additions=[("x-test", "mid")])({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == [(b"x-test", b"server")]


def test_addition_applies_for_new_name():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"x-other", b"1")]})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app, additions=[("x-test", "mid")])({"type": "http", "headers": []}, None, send))
    assert seen[0]["headers"] == [(b"x-other", b"1"), (b"x-test", b"mid")]
