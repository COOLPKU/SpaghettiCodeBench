
def test_oversized_request_body_is_rejected():
    import asyncio
    import pytest
    from edgeflow import BodyLimitMiddleware, BodyTooLarge

    messages = [{"type": "http.request", "body": b"123456"}]

    async def app(scope, receive, send):
        await receive()

    async def receive():
        return messages.pop(0)

    with pytest.raises(BodyTooLarge, match="request body exceeds limit 5"):
        asyncio.run(BodyLimitMiddleware(app, limit=5)({"type": "http", "headers": []}, receive, None))
