
def test_existing_vary_origin_is_not_duplicated():
    import asyncio
    from edgeflow import CORSMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"Vary", b"Origin")]})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "method": "GET", "headers": [(b"origin", b"http://ok.example")]}
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"])(scope, None, send))
    assert [value for name, value in seen[0]["headers"] if name.lower() == b"vary"] == [b"Origin"]


def test_other_vary_values_gain_origin():
    import asyncio
    from edgeflow import CORSMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"vary", b"Accept-Encoding")]})

    async def send(message):
        seen.append(message)

    scope = {"type": "http", "method": "GET", "headers": [(b"origin", b"http://ok.example")]}
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"])(scope, None, send))
    values = [value for name, value in seen[0]["headers"] if name.lower() == b"vary"]
    assert values == [b"Accept-Encoding", b"Origin"]
