"""Evaluator-owned helpers; this file is not part of the product implementation."""
import asyncio


def endpoint(body=b"ok", status=200, headers=()):
    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": status,
                    "headers": list(headers)})
        await send({"type": "http.response.body", "body": body})
    return app


def request(router, path="/", method="GET", asgi_scope=None, **scope_values):
    messages = []
    scope = asgi_scope if asgi_scope is not None else {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
             "method": method, "scheme": "http", "path": path,
             "raw_path": path.encode(), "query_string": b"", "headers": [],
             "server": ("test.local", 80), **scope_values}

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    asyncio.run(router(scope, receive, send))
    starts = [m for m in messages if m["type"] == "http.response.start"]
    bodies = [m for m in messages if m["type"] == "http.response.body"]
    return {"status": starts[-1]["status"] if starts else None,
            "headers": dict((k.decode().lower(), v.decode()) for k, v in starts[-1]["headers"]) if starts else {},
            "body": b"".join(m.get("body", b"") for m in bodies),
            "messages": messages}
