
def test_invalid_header_names_are_dropped():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"", b"a"), (b"bad name", b"b"), (b"good-name", b"c"), (b"tick:ok", b"d")]})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app)({"type": "http", "headers": []}, None, send))
    assert [name for name, value in seen[0]["headers"]] == [b"good-name", b"tick:ok"]
