
def test_simple_response_varies_on_origin():
    import asyncio
    from edgeflow import CORSMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "method": "GET", "headers": [(b"origin", b"http://ok.example")]}
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"])(scope, None, send))
    assert (b"vary", b"Origin") in seen[0]["headers"]


def test_unlisted_origin_has_no_vary():
    import asyncio
    from edgeflow import CORSMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "method": "GET", "headers": [(b"origin", b"http://bad.example")]}
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"])(scope, None, send))
    assert not [name for name, value in seen[0]["headers"] if name == b"vary"]
