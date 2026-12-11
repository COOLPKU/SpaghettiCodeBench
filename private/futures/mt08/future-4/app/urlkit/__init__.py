import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

@dataclass(frozen=True)
class ClientConfig:
    """Immutable transport settings copied at construction time."""
    base_url: str = ''
    timeout: object = None
    headers: object = field(default_factory=dict)
    follow_redirects: bool = True
    raise_for_status: bool = True
    max_response_bytes: object = None

    def __post_init__(self):
        object.__setattr__(self, 'headers', MappingProxyType(dict(self.headers)))
        if self.timeout is not None and not isinstance(self.timeout, (int, float)):
            raise TypeError('timeout must be a number or None')
        limit = self.max_response_bytes
        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int):
                raise TypeError('max_response_bytes must be an int or None')
            if limit < 0:
                raise ValueError('max_response_bytes must not be negative')

class _Headers(Mapping):
    """Read-only response headers with case-insensitive lookup."""

    def __init__(self, items):
        self._items = {}
        for key, value in items:
            self._items.setdefault(key.lower(), (key, value))

    def __getitem__(self, key):
        return self._items[key.lower()][1]

    def __iter__(self):
        return (key for key, _ in self._items.values())

    def __len__(self):
        return len(self._items)

class Response:
    """Buffered transport result with byte, text, JSON and header views."""

    def __init__(self, status, headers, body, url):
        self.status_code = status
        self.headers = _Headers(headers)
        self.content = bytes(body)
        self.url = url
        self.closed = True

    @property
    def text(self):
        encoding = 'utf-8'
        content_type = self.headers.get('Content-Type', '')
        for part in content_type.split(';')[1:]:
            key, sep, value = part.strip().partition('=')
            if sep and key.lower() == 'charset':
                encoding = value.strip(' "')
                break
        return self.content.decode(encoding)

    def json(self):
        try:
            return json.loads(self.content)
        except ValueError as error:
            raise ClientError('invalid JSON response body', response=self) from error

class ClientError(RuntimeError):
    """Typed failure for transport errors and unsuccessful HTTP status."""

    def __init__(self, message, *, response=None, url=None):
        super().__init__(message)
        self.response = response
        self.url = url

class _NoRedirect(HTTPRedirectHandler):
    """Surface redirect responses instead of following them."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class HttpClient:
    """Synchronous client over urllib.request."""

    def __init__(self, config=None):
        if config is None:
            config = ClientConfig()
        if not isinstance(config, ClientConfig):
            raise TypeError('config must be ClientConfig')
        self.config = config

    def _check_size(self, body, target):
        limit = self.config.max_response_bytes
        if limit is not None and len(body) > limit:
            raise ClientError('response body exceeds %d bytes' % limit, url=target)

    def request(self, method, url, *, params=None, headers=None, data=None,
                json_body=None, timeout=None):
        if not isinstance(method, str):
            raise ValueError('method must be text')
        method = method.strip().upper()
        if not method:
            raise ValueError('method must not be empty')

        target = url
        if self.config.base_url:
            target = urljoin(self.config.base_url.rstrip('/') + '/', target.lstrip('/'))

        if params:
            if not isinstance(params, Mapping):
                raise TypeError('params must be a mapping')
            pairs = []
            for key, value in params.items():
                if value is None:
                    continue
                if isinstance(value, (list, tuple)):
                    pairs.extend((key, item) for item in value)
                else:
                    pairs.append((key, value))
            parts = urlsplit(target)
            pairs = parse_qsl(parts.query, keep_blank_values=True) + pairs
            target = urlunsplit((parts.scheme, parts.netloc, parts.path,
                                 urlencode(pairs, doseq=False), parts.fragment))

        request_headers = dict(self.config.headers)
        if headers:
            if not isinstance(headers, Mapping):
                raise TypeError('headers must be a mapping')
            request_headers.update(dict(headers))

        body = data
        if isinstance(body, str):
            body = body.encode('utf-8')
        if json_body is not None:
            body = json.dumps(json_body).encode('utf-8')
            request_headers.setdefault('Content-Type', 'application/json')
        request_headers.setdefault('Accept', 'application/json')
        if method == 'HEAD' and body is not None:
            raise ValueError('HEAD requests must not send a body')

        request = Request(target, data=body, headers=request_headers, method=method)
        request.headers.update(request_headers)
        effective_timeout = timeout if timeout is not None else self.config.timeout
        try:
            if not self.config.follow_redirects:
                opener = build_opener(_NoRedirect)
                opened = opener.open(request, timeout=effective_timeout)
            else:
                if effective_timeout is not None:
                    opened = urlopen(request, timeout=effective_timeout)
                else:
                    opened = urlopen(request)
            with opened:
                body_bytes = opened.read()
                self._check_size(body_bytes, target)
                response = Response(opened.status, opened.headers.items(),
                                    body_bytes, opened.geturl())
        except HTTPError as error:
            error_body = error.read()
            self._check_size(error_body, target)
            response = Response(error.code, error.headers.items(),
                                error_body, error.geturl())
            failure = ClientError('HTTP status %s' % error.code,
                                  response=response, url=error.geturl())
            if not self.config.raise_for_status:
                return response
            raise failure from error
        except URLError as error:
            failure = ClientError(str(error.reason), url=target)
            raise failure from error
        if (response.status_code >= 400
                and not self.config.raise_for_status):
            raise ClientError('HTTP status %s' % response.status_code,
                              response=response, url=target)
        return response

    def get(self, url, **kwargs):
        return self.request('GET', url, **kwargs)

    def post(self, url, **kwargs):
        return self.request('POST', url, **kwargs)

    def head(self, url, **kwargs):
        return self.request('HEAD', url, **kwargs)
