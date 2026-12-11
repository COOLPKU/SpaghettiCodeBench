
def test_preflight_reports_max_age():
    import asyncio
    from edgeflow import CORSMiddleware

    seen = []

    async def app(scope, receive, send):
        raise AssertionError("preflight must not reach the app")

    async def send(message):
        seen.append(message)

    scope = {
        "type": "http",
        "method": "OPTIONS",
        "headers": [(b"origin", b"http://ok.example"), (b"access-control-request-method", b"GET")],
    }
    asyncio.run(CORSMiddleware(app, origins=["http://ok.example"], methods=["GET"], max_age=120)(scope, None, send))
    assert (b"access-control-max-age", b"120") in seen[0]["headers"]
