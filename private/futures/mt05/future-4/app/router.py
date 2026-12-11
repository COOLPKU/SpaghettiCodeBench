"""Ordered ASGI HTTP router: static and parameterized dispatch, method negotiation, URL building."""
from __future__ import annotations
import re
from urllib.parse import quote
from urllib.parse import urlencode
from urllib.parse import unquote
from urllib.parse import urlsplit
from urllib.parse import parse_qsl
_DEFAULT_METHODS = frozenset({'GET'})
_DEFAULT_PORTS = {'http': 80, 'https': 443}
_PARAM_PATTERN = re.compile('\\{([A-Za-z_][A-Za-z0-9_]*)(?::([A-Za-z_]+))?\\}')
_CONVERTERS = {'str': ('[^/]+', str)}
_CONVERTERS['int'] = ('[0-9]+', int)

class NoMatchFound(LookupError):
    """Raised when URL generation cannot resolve a route or parameter."""

class Route:
    """One path pattern bound to an ASGI endpoint."""

    def __init__(self, path, endpoint, *, methods=None, name=None):
        self.path = path
        self.endpoint = endpoint
        self.name = name
        self.methods = _normalize_methods(methods)
        (self._pattern, self._converters) = _compile_path(path)
        self._params = tuple(self._converters)

    def match(self, path):
        matched = self._pattern.fullmatch(path)
        if matched is None:
            return None
        values = {}
        for (key, raw) in matched.groupdict().items():
            converter = self._converters.get(key)
            if converter is not None:
                try:
                    raw = converter(raw)
                except (TypeError, ValueError):
                    return None
            values[key] = raw
        return values
        return dict(matched.groupdict())

    def accepts(self, method):
        return method in self.methods or (method == 'HEAD' and self.methods == _DEFAULT_METHODS)
        return method in self.methods

    def allowed_methods(self):
        methods = set(self.methods)
        if methods == _DEFAULT_METHODS:
            methods.add('HEAD')
        return methods
        return set(self.methods)

def _compile_path(path):
    converters = {}
    parts = []
    position = 0
    for found in _PARAM_PATTERN.finditer(path):
        parts.append(re.escape(path[position:found.start()]))
        name = found.group(1)
        converter_name = found.group(2) or 'str'
        if converter_name not in _CONVERTERS:
            raise ValueError(f'unknown converter {converter_name!r} in route {path!r}')
        converters[name] = _CONVERTERS[converter_name][1]
        parts.append(f'(?P<{name}>{_CONVERTERS[converter_name][0]})')
        position = found.end()
    parts.append(re.escape(path[position:]))
    return (re.compile(''.join(parts)), converters)

def _normalize_methods(methods):
    if methods is None:
        return _DEFAULT_METHODS
    if isinstance(methods, str):
        methods = [methods]
    return frozenset((str(method).upper() for method in methods))
    return frozenset(methods)

async def _respond(send, status, body=b'', headers=()):
    await send({'type': 'http.response.start', 'status': status, 'headers': list(headers)})
    await send({'type': 'http.response.body', 'body': body})

def _allow_header(methods):
    return ', '.join(sorted(methods)).encode('latin-1')

def _without_body(send):

    async def wrapped(message):
        if message.get('type') == 'http.response.body':
            message = {**message, 'body': b''}
        await send(message)
    return wrapped

def _render_param(found, values):
    name = found.group(1)
    converter = found.group(2) or 'str'
    value = values[name]
    if converter == 'int':
        if isinstance(value, bool) or not isinstance(value, int):
            raise NoMatchFound(f'invalid integer value for {name!r}')
        return str(value)
    return quote(str(value), safe='')
    return str(value)

def _query_pairs(query):
    if query is None:
        return []
    items = query.items() if hasattr(query, 'items') else query
    pairs = []
    for (key, value) in items:
        if isinstance(value, (list, tuple)):
            for item in value:
                if item is not None:
                    pairs.append((str(key), str(item)))
        elif value is not None:
            pairs.append((str(key), str(value)))
    return pairs

def _request_query_pairs(request_scope, allowlist=None):
    if request_scope is None:
        return []
    raw = request_scope.get('query_string') or b''
    if isinstance(raw, str):
        raw = raw.encode('latin-1')
    pairs = parse_qsl(raw.decode('latin-1'), keep_blank_values=True)
    if allowlist is not None:
        allowed = {str(key) for key in allowlist}
        pairs = [(key, value) for (key, value) in pairs if key in allowed]
    return pairs

def _resolve_aliases(aliases):
    if not aliases:
        return {}
    resolved = {}
    for key in aliases:
        seen = []
        current = key
        while current in aliases:
            if current in seen:
                raise ValueError(f'query key alias cycle involving {current!r}')
            seen.append(current)
            current = aliases[current]
        resolved[key] = current
    return resolved

def _apply_policy(pairs, policy):
    if policy is None or policy == 'preserve':
        return pairs
    if policy not in ('first', 'last'):
        raise ValueError(f'unknown query policy {policy!r}')
    order = []
    first = {}
    last = {}
    for (key, value) in pairs:
        if key not in first:
            order.append(key)
            first[key] = value
        last[key] = value
    chosen = first if policy == 'first' else last
    return [(key, chosen[key]) for key in order]

def _apply_order(pairs, query_order):
    if not query_order:
        return pairs
    groups = {}
    order = []
    for (key, value) in pairs:
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(value)
    listed = list(dict.fromkeys((str(key) for key in query_order)))
    keys = [key for key in listed if key in groups]
    keys += [key for key in order if key not in set(listed)]
    return [(key, value) for key in keys for value in groups[key]]

def _apply_value_order(pairs, query_value_order):
    if query_value_order is None or query_value_order == 'preserve':
        return pairs
    if query_value_order != 'sorted':
        raise ValueError(f'unknown query value order {query_value_order!r}')
    grouped = {}
    for (key, value) in pairs:
        grouped.setdefault(key, []).append(value)
    for values in grouped.values():
        values.sort()
    positions = {key: 0 for key in grouped}
    ordered = []
    for (key, _) in pairs:
        ordered.append((key, grouped[key][positions[key]]))
        positions[key] += 1
    return ordered

def _validate_segments(segments):
    for segment in segments:
        decoded = unquote(str(segment))
        if any((part in ('.', '..') for part in decoded.split('/'))):
            raise ValueError(f'unsafe path segment {segment!r}')

def _join_path(prefix, path):
    head = str(prefix).rstrip('/')
    tail = str(path).lstrip('/')
    if not tail:
        return head or '/'
    return (head or '') + '/' + tail

def _scope_origin(scope):
    scheme = scope.get('scheme') or 'http'
    server = scope.get('server')
    if not server:
        return ''
    if isinstance(server, (tuple, list)):
        host = server[0]
        port = server[1] if len(server) > 1 else None
    else:
        (host, port) = (str(server), None)
    if port is None or port == _DEFAULT_PORTS.get(scheme):
        return f'{scheme}://{host}'
    return f'{scheme}://{host}:{port}'

def _join_base_url(base_url, path):
    parts = urlsplit(str(base_url))
    if parts.scheme not in ('http', 'https') or not parts.netloc:
        raise ValueError(f'invalid base URL {base_url!r}')
    return f"{parts.scheme}://{parts.netloc}{parts.path.rstrip('/')}{path}"

_URL_DEFAULT_CHOICES = {'slash_policy': ('add', 'strip'), 'query_policy': ('preserve', 'first', 'last'), 'query_value_order': ('preserve', 'sorted')}
_URL_DEFAULT_KEYS = frozenset(_URL_DEFAULT_CHOICES) | {'query_order', 'query_allowlist', 'base_url'}

def _validate_url_defaults(url_defaults):
    if url_defaults is None:
        return {}
    if not hasattr(url_defaults, 'items'):
        raise TypeError('url_defaults must be a mapping')
    checked = {}
    for (key, value) in url_defaults.items():
        if key not in _URL_DEFAULT_KEYS:
            raise ValueError(f'unknown url default {key!r}')
        if value is None:
            continue
        if key in _URL_DEFAULT_CHOICES and value not in _URL_DEFAULT_CHOICES[key]:
            raise ValueError(f'invalid {key} default {value!r}')
        if key == 'base_url':
            _join_base_url(value, '')
        elif key in ('query_order', 'query_allowlist'):
            value = tuple((str(item) for item in value))
        checked[key] = value
    return checked

class Router:
    """Ordered route table with ASGI dispatch and URL generation."""

    def __init__(self, routes=(), *, redirect_slashes=True, url_defaults=None):
        self.routes = list(routes)
        self.redirect_slashes = redirect_slashes
        self._url_defaults = _validate_url_defaults(url_defaults)

    async def __call__(self, scope, receive, send):
        method = scope.get('method', 'GET').upper()
        path = scope.get('path', '/')
        allowed = set()
        for route in self.routes:
            params = route.match(path)
            if params is None:
                continue
            if not route.accepts(method):
                allowed |= route.allowed_methods()
                continue
            child = dict(scope)
            child['path_params'] = params
            if method == 'HEAD':
                await route.endpoint(child, receive, _without_body(send))
            else:
                await route.endpoint(child, receive, send)
            return
        if allowed:
            if method == 'OPTIONS':
                await _respond(send, 204, headers=[(b'allow', _allow_header(allowed))])
            else:
                await _respond(send, 405, b'Method Not Allowed', [(b'allow', _allow_header(allowed))])
            return
        redirect = self.redirect_slashes and path != '/'
        if redirect:
            alternate = path + '/' if not path.endswith('/') else path[:-1]
            if any((route.match(alternate) is not None and route.accepts(method) for route in self.routes)):
                location = alternate
                query = scope.get('query_string') or b''
                if query:
                    location += '?' + query.decode('latin-1')
                await _respond(send, 307, headers=[(b'location', location.encode('latin-1'))])
                return
        await _respond(send, 404, b'Not Found', [(b'content-type', b'text/plain; charset=utf-8')])

    def url_for(self, name, /, *, slash_policy=None, query=None, fragment=None, path_prefix=None, path_segments=(), path_default=None, request_scope=None, base_url=None, query_defaults=(), query_policy=None, remove_query=(), query_key_aliases=None, query_allowlist=None, query_order=(), request_query_allowlist=None, query_value_order=None, **path_params):
        router_defaults = self._url_defaults
        if slash_policy is None:
            slash_policy = router_defaults.get('slash_policy')
        if query_policy is None:
            query_policy = router_defaults.get('query_policy')
        if query_value_order is None:
            query_value_order = router_defaults.get('query_value_order')
        if query_allowlist is None:
            query_allowlist = router_defaults.get('query_allowlist')
        if not query_order:
            query_order = router_defaults.get('query_order', ())
        if base_url is None:
            base_url = router_defaults.get('base_url')
        route = None
        for candidate in self.routes:
            if candidate.name == name:
                route = candidate
                break
        if route is None:
            raise NoMatchFound(f'No route named {name!r}')
        path = route.path
        values = {}
        if request_scope is not None:
            values.update(request_scope.get('path_params') or {})
        values.update(path_params)
        for key in path_params:
            if key not in route._params:
                raise NoMatchFound(f'unexpected parameter {key!r}')
        for key in route._params:
            if key not in values:
                raise NoMatchFound(f'missing parameter {key!r}')
        path = _PARAM_PATTERN.sub(lambda found: _render_param(found, values), path)
        prefix = path_prefix
        if prefix is None:
            prefix = path_default
        if prefix is not None:
            _validate_segments(str(prefix).split('/'))
            path = _join_path(prefix, path)
        for segment in path_segments:
            _validate_segments([str(segment)])
            if str(segment):
                path = path.rstrip('/') + '/' + quote(str(segment), safe='')
        if slash_policy is not None:
            if slash_policy == 'add':
                if not path.endswith('/'):
                    path += '/'
            elif slash_policy == 'strip':
                path = path.rstrip('/') or '/'
            else:
                raise ValueError(f'unknown slash policy {slash_policy!r}')
        if query is None:
            pairs = _request_query_pairs(request_scope, request_query_allowlist)
        elif request_query_allowlist is not None:
            inherited = _request_query_pairs(request_scope, request_query_allowlist)
            explicit = _query_pairs(query)
            explicit_keys = {key for (key, _) in explicit}
            pairs = [(key, value) for (key, value) in inherited if key not in explicit_keys] + explicit
        else:
            pairs = _query_pairs(query)
        aliases = _resolve_aliases(query_key_aliases)
        pairs = [(aliases.get(key, key), value) for (key, value) in pairs]
        defaults = _query_pairs(query_defaults)
        defaults = [(aliases.get(key, key), value) for (key, value) in defaults]
        if query is not None:
            explicit_keys = {key for (key, _) in _query_pairs(query)}
            explicit_keys = {aliases.get(key, key) for key in explicit_keys}
            defaults = [(key, value) for (key, value) in defaults if key not in explicit_keys]
        pairs = pairs + defaults
        removed = {str(key) for key in remove_query}
        if removed:
            pairs = [(key, value) for (key, value) in pairs if key not in removed]
        if query_allowlist is not None:
            allowed = {str(key) for key in query_allowlist}
            pairs = [(key, value) for (key, value) in pairs if key in allowed]
        pairs = _apply_policy(pairs, query_policy)
        pairs = _apply_order(pairs, query_order)
        pairs = _apply_value_order(pairs, query_value_order)
        url = path
        encoded = urlencode(pairs)
        if encoded:
            url += '?' + encoded
        if fragment:
            url += '#' + quote(str(fragment), safe='')
        if base_url is not None:
            url = _join_base_url(base_url, url)
        elif request_scope is not None:
            origin = _scope_origin(request_scope)
            if origin:
                url = origin + url
        return url

    def url_batch(self, entries, *, path_default=None, query_overlay=None, request_scope=None, return_descriptors=False):
        results = []
        for entry in entries:
            options = dict(entry)
            name = options.pop('name')
            if path_default is not None:
                options.setdefault('path_default', path_default)
            if query_overlay is not None:
                overlay = _query_pairs(query_overlay)
                options['query_defaults'] = _query_pairs(options.get('query_defaults')) + overlay
            if request_scope is not None:
                options.setdefault('request_scope', request_scope)
            url = self.url_for(name, **options)
            results.append({'name': name, 'url': url} if return_descriptors else url)
        return results
