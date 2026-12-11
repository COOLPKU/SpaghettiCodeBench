from __future__ import annotations

import gzip

def _checked_name(name, option):
    encoded = name.lower().encode('latin1')
    if not encoded or not all(33 <= byte <= 126 for byte in encoded):
        raise ValueError(f'invalid header name in {option}: {name!r}')
    return encoded


def _checked_value(value, option):
    encoded = value.encode('latin1')
    if any(byte in (0, 10, 13) for byte in encoded):
        raise ValueError(f'invalid header value in {option}: {value!r}')
    return encoded


def _checked_pairs(pairs, option):
    return tuple((_checked_name(name, option), _checked_value(value, option)) for name, value in pairs)


def _checked_list_tokens(tokens, option, convert):
    checked = []
    for token in tokens:
        text = convert(token)
        if ',' in text:
            raise ValueError(f'invalid entry in {option}: {token!r}')
        _checked_name(text, option)
        checked.append(text)
    return tuple(checked)


class HeadersMiddleware:
    def __init__(self, app, additions=(), removals=(), replacements=(), append=(), request_additions=()):
        self.app = app
        self.additions = _checked_pairs(additions, 'additions')
        self.removals = frozenset(_checked_name(name, 'removals') for name in removals)
        self.replacements = _checked_pairs(replacements, 'replacements')
        self.append = _checked_pairs(append, 'append')
        self.request_additions = _checked_pairs(request_additions, 'request_additions')

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        scope = dict(scope)
        present = {name for name, value in scope.get('headers', [])}
        scope['headers'] = list(scope.get('headers', [])) + [
            (name, value) for name, value in self.request_additions if name not in present
        ]

        async def send_wrapper(message):
            if message['type'] == 'http.response.start':
                message = dict(message)
                headers = list(message.get('headers', []))
                headers = [(name, value) for name, value in headers if name.lower() not in self.removals]
                for name, value in self.replacements:
                    if any(key.lower() == name for key, item in headers):
                        headers = [(key, item) for key, item in headers if key.lower() != name]
                        headers.append((name, value))
                headers.extend(self.append)
                present = {name.lower() for name, value in headers}
                headers.extend((name, value) for name, value in self.additions if name not in present)
                headers = [(name, value.strip()) for name, value in headers]
                headers = [(name, value) for name, value in headers if name and all(33 <= byte <= 126 for byte in name)]
                headers.sort(key=lambda pair: pair[0])
                message['headers'] = headers
            await send(message)

        await self.app(scope, receive, send_wrapper)


class CORSMiddleware:
    def __init__(self, app, origins=(), methods=('GET',), headers=(), credentials=False, max_age=600):
        self.app = app
        self.origins = frozenset(origins)
        self.methods = _checked_list_tokens(methods, 'methods', str.upper)
        self.headers = _checked_list_tokens(headers, 'headers', str.lower)
        self.credentials = credentials
        self.max_age = max_age

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        request_headers = dict(scope.get('headers', []))
        origin = request_headers.get(b'origin', b'').decode('latin1')
        allowed_origin = origin in self.origins
        requested_method = request_headers.get(b'access-control-request-method')
        if scope.get('method') == 'OPTIONS' and requested_method is not None:
            method = requested_method.decode('latin1').upper()
            requested_headers = [
                part.strip().lower()
                for part in request_headers.get(b'access-control-request-headers', b'').decode('latin1').split(',')
                if part.strip()
            ]
            allowed = allowed_origin and method in self.methods and all(name in self.headers for name in requested_headers)
            response_headers = [(b'content-length', b'0')]
            if allowed:
                response_headers.append((b'access-control-allow-origin', origin.encode('latin1')))
                response_headers.append((b'access-control-allow-methods', ', '.join(self.methods).encode('latin1')))
                if requested_headers:
                    response_headers.append((b'access-control-allow-headers', ', '.join(self.headers).encode('latin1')))
                response_headers.append((b'access-control-max-age', str(self.max_age).encode('latin1')))
                response_headers.append((b'vary', b'Origin'))
                if self.credentials:
                    response_headers.append((b'access-control-allow-credentials', b'true'))
            await send({'type': 'http.response.start', 'status': 204 if allowed else 400, 'headers': response_headers})
            await send({'type': 'http.response.body', 'body': b''})
            return

        async def send_wrapper(message):
            if message['type'] == 'http.response.start' and allowed_origin:
                message = dict(message)
                headers = list(message.get('headers', []))
                headers = [(name, value) for name, value in headers if name.lower() != b'access-control-allow-origin']
                headers.append((b'access-control-allow-origin', origin.encode('latin1')))
                vary_tokens = [
                    part.strip().lower()
                    for name, value in headers
                    if name.lower() == b'vary'
                    for part in value.split(b',')
                ]
                if b'origin' not in vary_tokens:
                    headers.append((b'vary', b'Origin'))
                if self.credentials:
                    headers.append((b'access-control-allow-credentials', b'true'))
                message['headers'] = headers
            await send(message)

        await self.app(scope, receive, send_wrapper)


class GZipMiddleware:
    def __init__(self, app, minimum_size=500, maximum_size=1000000):
        self.app = app
        self.minimum_size = minimum_size
        self.maximum_size = maximum_size

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        accepted = [part.strip().lower() for part in dict(scope.get('headers', [])).get(b'accept-encoding', b'').split(b',')]
        if b'gzip' not in accepted:
            return await self.app(scope, receive, send)
        start = None
        chunks = []

        async def send_wrapper(message):
            nonlocal start
            if message['type'] == 'http.response.start':
                start = dict(message)
                return
            if message['type'] != 'http.response.body':
                await send(message)
                return
            chunks.append(message.get('body', b''))
            if message.get('more_body', False):
                return
            body = b''.join(chunks)
            headers = list(start.get('headers', [])) if start is not None else []
            if len(body) > self.maximum_size:
                raise ValueError('response body exceeds maximum_size')
            if len(body) >= self.minimum_size and not any(name.lower() == b'content-encoding' for name, value in headers):
                headers = [(name, value) for name, value in headers if name.lower() != b'content-length']
                body = gzip.compress(body, mtime=0)
                headers.append((b'content-encoding', b'gzip'))
                headers.append((b'content-length', str(len(body)).encode('latin1')))
            await send(dict(start, headers=headers) if start is not None else {'type': 'http.response.start', 'status': 200, 'headers': headers})
            await send(dict(message, body=body, more_body=False))

        await self.app(scope, receive, send_wrapper)


class BodyTooLarge(Exception):
    def __init__(self, limit):
        self.limit = limit
        super().__init__(f'request body exceeds limit {limit}')

class BodyLimitMiddleware:
    def __init__(self, app, limit):
        if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
            raise ValueError('limit must be a positive integer')
        self.app = app
        self.limit = limit

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        size = 0

        declared = dict(scope.get('headers', [])).get(b'content-length')
        if declared is not None and declared.isdigit() and int(declared) > self.limit:
            raise BodyTooLarge(self.limit)

        async def limited_receive():
            nonlocal size
            message = await receive()
            body = message.get('body', b'') if message['type'] == 'http.request' else b''
            size += len(body)
            if size > self.limit:
                raise BodyTooLarge(self.limit)
            return message

        await self.app(scope, limited_receive, send)


class ExceptionMiddleware:
    def __init__(self, app, handlers=None):
        self.app = app
        self.handlers = dict(handlers or {})

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        started = False

        async def tracked_send(message):
            nonlocal started
            if message['type'] == 'http.response.start':
                started = True
            await send(message)
        try:
            await self.app(scope, receive, tracked_send)
        except Exception as exc:
            if started:
                raise
            handler = self.handlers.get(type(exc))
            if handler is not None:
                status, body = handler(exc)
            elif isinstance(exc, ValueError):
                status, body = 400, b'bad request'
            elif isinstance(exc, BodyTooLarge):
                status, body = 413, b'request body too large'
            else:
                raise
            await send({'type': 'http.response.start', 'status': status, 'headers': [(b'content-length', str(len(body)).encode('latin1'))]})
            await send({'type': 'http.response.body', 'body': body})
