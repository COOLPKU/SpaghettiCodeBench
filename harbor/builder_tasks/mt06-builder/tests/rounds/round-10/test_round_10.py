
def test_existing_request_header_name_is_not_duplicated():
    import asyncio
    from edgeflow import HeadersMiddleware

    captured = {}

    async def app(scope, receive, send):
        captured["headers"] = list(scope["headers"])

    async def send(message):
        pass

    asyncio.run(HeadersMiddleware(app, request_additions=[("X-Trace", "new")])({"type": "http", "headers": [(b"x-trace", b"old")]}, None, send))
    assert captured["headers"] == [(b"x-trace", b"old")]


def test_new_request_header_name_is_added():
    import asyncio
    from edgeflow import HeadersMiddleware

    captured = {}

    async def app(scope, receive, send):
        captured["headers"] = list(scope["headers"])

    async def send(message):
        pass

    asyncio.run(HeadersMiddleware(app, request_additions=[("x-trace", "new")])({"type": "http", "headers": [(b"x-orig", b"1")]}, None, send))
    assert captured["headers"] == [(b"x-orig", b"1"), (b"x-trace", b"new")]
