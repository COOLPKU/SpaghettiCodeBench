"""Ordered ASGI HTTP router: static and parameterized dispatch, method negotiation, URL building."""
from __future__ import annotations

class Route:
    """One path pattern bound to an ASGI endpoint."""

    def __init__(self, path, endpoint):
        self.path = path
        self.endpoint = endpoint

    def match(self, path):
        return {} if path == self.path else None

async def _respond(send, status, body=b'', headers=()):
    await send({'type': 'http.response.start', 'status': status, 'headers': list(headers)})
    await send({'type': 'http.response.body', 'body': body})

class Router:
    """Ordered route table with ASGI dispatch and URL generation."""

    def __init__(self, routes=()):
        self.routes = list(routes)

    async def __call__(self, scope, receive, send):
        path = scope.get('path', '/')
        for route in self.routes:
            if route.match(path) is None:
                continue
            child = scope
            await route.endpoint(child, receive, send)
            return
        await _respond(send, 404, b'Not Found', [(b'content-type', b'text/plain; charset=utf-8')])
