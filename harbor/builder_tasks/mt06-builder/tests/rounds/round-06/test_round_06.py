
def test_response_headers_are_sorted():
    import asyncio
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"z-last", b"1"), (b"a-first", b"2"), (b"m-mid", b"3")]})

    async def send(message):
        seen.append(message)

    asyncio.run(HeadersMiddleware(app)({"type": "http", "headers": []}, None, send))
    assert [name for name, value in seen[0]["headers"]] == [b"a-first", b"m-mid", b"z-last"]
