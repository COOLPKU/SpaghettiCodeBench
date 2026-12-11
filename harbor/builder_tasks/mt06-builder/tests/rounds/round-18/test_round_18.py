
def test_credentials_are_allowed_for_simple_response():
    import asyncio
    from edgeflow import CORSMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "method": "GET", "headers": [(b"origin", b"http://ok.example")]}
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"], credentials=True)(scope, None, send))
    assert (b"access-control-allow-credentials", b"true") in seen[0]["headers"]


def test_credentials_header_absent_when_disabled():
    import asyncio
    from edgeflow import CORSMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "method": "GET", "headers": [(b"origin", b"http://ok.example")]}
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"])(scope, None, send))
    assert not [name for name, value in seen[0]["headers"] if name == b"access-control-allow-credentials"]
