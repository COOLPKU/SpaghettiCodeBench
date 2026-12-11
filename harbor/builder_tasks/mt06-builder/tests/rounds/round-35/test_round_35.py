
def test_declared_content_length_is_rejected():
    import asyncio
    import pytest
    from edgeflow import BodyLimitMiddleware, BodyTooLarge

    called = []
    messages = [{"type": "http.request", "body": b"1"}]

    async def app(scope, receive, send):
        called.append(True)
        await receive()

    async def receive():
        return messages.pop(0)

    scope = {"type": "http", "headers": [(b"content-length", b"100")]}
    with pytest.raises(BodyTooLarge):
        asyncio.run(BodyLimitMiddleware(app, limit=10)(scope, receive, None))
    assert called == []
    assert len(messages) == 1


def test_small_declared_content_length_still_streams():
    import asyncio
    from edgeflow import BodyLimitMiddleware

    messages = [{"type": "http.request", "body": b"1234"}]
    seen = []

    async def app(scope, receive, send):
        seen.append(await receive())

    async def receive():
        return messages.pop(0)

    scope = {"type": "http", "headers": [(b"content-length", b"4")]}
    asyncio.run(BodyLimitMiddleware(app, limit=10)(scope, receive, None))
    assert seen == [{"type": "http.request", "body": b"1234"}]
