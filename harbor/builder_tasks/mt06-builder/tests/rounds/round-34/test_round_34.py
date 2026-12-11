
def test_missing_body_key_counts_as_empty():
    import asyncio
    from edgeflow import BodyLimitMiddleware

    messages = [{"type": "http.request"}]
    seen = []

    async def app(scope, receive, send):
        seen.append(await receive())

    async def receive():
        return messages.pop(0)

    asyncio.run(BodyLimitMiddleware(app, limit=1)({"type": "http", "headers": []}, receive, None))
    assert seen == [{"type": "http.request"}]
