
def test_existing_allow_origin_is_replaced():
    import asyncio
    from edgeflow import CORSMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"access-control-allow-origin", b"*")]})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "method": "GET", "headers": [(b"origin", b"http://ok.example")]}
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"])(scope, None, send))
    values = [value for name, value in seen[0]["headers"] if name == b"access-control-allow-origin"]
    assert values == [b"http://ok.example"]
