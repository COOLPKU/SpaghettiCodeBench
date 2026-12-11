
def test_body_limit_error_reports_limit():
    import asyncio
    import pytest
    from edgeflow import BodyLimitMiddleware, BodyTooLarge

    messages = [{"type": "http.request", "body": b"123456"}]

    async def app(scope, receive, send):
        await receive()

    async def receive():
        return messages.pop(0)

    with pytest.raises(BodyTooLarge) as caught:
        asyncio.run(BodyLimitMiddleware(app, limit=5)({"type": "http", "headers": []}, receive, None))
    assert caught.value.limit == 5
    assert str(caught.value) == "request body exceeds limit 5"
