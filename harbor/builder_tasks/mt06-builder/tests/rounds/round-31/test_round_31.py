
def test_multiple_chunks_accumulate():
    import asyncio
    import pytest
    from edgeflow import BodyLimitMiddleware, BodyTooLarge

    messages = [{"type": "http.request", "body": b"12"}, {"type": "http.request", "body": b"345"}]
    seen = []

    async def app(scope, receive, send):
        seen.append((await receive())["body"])
        await receive()

    async def receive():
        return messages.pop(0)

    with pytest.raises(BodyTooLarge):
        asyncio.run(BodyLimitMiddleware(app, limit=4)({"type": "http", "headers": []}, receive, None))
    assert seen == [b"12"]


def test_chunks_within_limit_are_forwarded():
    import asyncio
    from edgeflow import BodyLimitMiddleware

    messages = [{"type": "http.request", "body": b"12"}, {"type": "http.request", "body": b"34"}]
    seen = []

    async def app(scope, receive, send):
        seen.append((await receive())["body"])
        seen.append((await receive())["body"])

    async def receive():
        return messages.pop(0)

    asyncio.run(BodyLimitMiddleware(app, limit=4)({"type": "http", "headers": []}, receive, None))
    assert seen == [b"12", b"34"]
