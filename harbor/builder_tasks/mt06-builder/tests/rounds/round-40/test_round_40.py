
def test_error_after_response_start_propagates():
    import asyncio
    import pytest
    from edgeflow import ExceptionMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        raise ValueError("late")

    async def send(message):
        seen.append(message)

    with pytest.raises(ValueError):
        asyncio.run(ExceptionMiddleware(app)({"type": "http", "method": "GET", "headers": []}, None, send))
    assert [message["type"] for message in seen] == ["http.response.start"]
