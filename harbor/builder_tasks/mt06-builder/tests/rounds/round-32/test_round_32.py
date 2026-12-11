
def test_non_http_scope_bypasses_limit():
    import asyncio
    from edgeflow import BodyLimitMiddleware

    captured = {}

    async def receive():
        return {"type": "lifespan.startup"}

    async def app(scope, inner_receive, send):
        captured["receive"] = inner_receive
        captured["message"] = await inner_receive()

    asyncio.run(BodyLimitMiddleware(app, limit=1)({"type": "lifespan"}, receive, None))
    assert captured["receive"] is receive
    assert captured["message"] == {"type": "lifespan.startup"}
