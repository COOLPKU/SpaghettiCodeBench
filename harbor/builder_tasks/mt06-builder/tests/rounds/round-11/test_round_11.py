
def test_allowed_origin_is_added_to_simple_response():
    import asyncio
    from edgeflow import CORSMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"text/plain")]})
        await send({"type": "http.response.body", "body": b"ok"})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "method": "GET", "headers": [(b"origin", b"http://ok.example")]}
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"])(scope, None, send))
    assert (b"access-control-allow-origin", b"http://ok.example") in seen[0]["headers"]
    assert (b"content-type", b"text/plain") in seen[0]["headers"]


def test_unlisted_origin_gets_no_cors_header():
    import asyncio
    from edgeflow import CORSMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "method": "GET", "headers": [(b"origin", b"http://bad.example")]}
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"])(scope, None, send))
    assert not [name for name, value in seen[0]["headers"] if name == b"access-control-allow-origin"]
