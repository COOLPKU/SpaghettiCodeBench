import io
from urllib.error import HTTPError, URLError
from urllib.request import Request

import urlkit
from urlkit import ClientConfig, ClientError, HttpClient, Response


class Transport:
    """Minimal opened-response stand-in used instead of a live socket."""

    def __init__(self, status=200, headers=None, body=b'', url=None):
        self.closed = False
        self.status = status
        self.headers = {} if headers is None else dict(headers)
        self._body = body
        self._url = url

    def read(self):
        return self._body

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True
        return None


def header(request, name):
    for key, value in request.headers.items():
        if key.lower() == name.lower():
            return value
    return None


def patch_urlopen(fake):
    original = urlkit.urlopen
    urlkit.urlopen = fake
    return original


def main():
    seen = []

    def opener(request, timeout=None):
        seen.append((request, timeout))
        return Transport(201, {'Content-Type': 'text/plain'}, b'created',
                         request.full_url)

    def forbidden(request, timeout=None):
        raise AssertionError('module urlopen must not run when an opener is set')

    config = ClientConfig(timeout=3, headers={'X-Token': 'abc'}, opener=opener)
    original = patch_urlopen(forbidden)
    try:
        client = HttpClient(config)
        response = client.get('http://example.test/items', params={'q': 'a b'},
                              headers={'X-Trace': 't1'})
        assert len(seen) == 1, seen
        request, timeout = seen[0]
        assert isinstance(request, Request), request
        assert request.get_method() == 'GET'
        assert request.full_url == 'http://example.test/items?q=a+b', request.full_url
        assert header(request, 'Accept') == 'application/json'
        assert header(request, 'X-Token') == 'abc'
        assert header(request, 'X-Trace') == 't1'
        assert timeout == 3, timeout
        assert isinstance(response, Response)
        assert response.status_code == 201
        assert response.content == b'created'
        assert response.text == 'created'
        assert response.url == 'http://example.test/items?q=a+b'

        # a call-time timeout still overrides the configured one
        client.get('http://example.test/items', timeout=0.5)
        assert seen[-1][1] == 0.5, seen[-1][1]

        # the injected opener wins over the no-redirect transport policy
        redirects = []

        def redirect_opener(request, timeout=None):
            redirects.append(request)
            return Transport(302, {}, b'', request.full_url)

        HttpClient(ClientConfig(opener=redirect_opener, follow_redirects=False,
                                 raise_for_status=False)).get('http://example.test/old')
        assert len(redirects) == 1
    finally:
        urlkit.urlopen = original

    # without an opener the module transport is still used
    calls = []

    def transport(request, timeout=None):
        calls.append(request)
        return Transport(200, {}, b'ok', request.full_url)

    original = patch_urlopen(transport)
    try:
        plain = HttpClient().get('http://example.test/plain')
    finally:
        urlkit.urlopen = original
    assert len(calls) == 1
    assert calls[0].full_url == 'http://example.test/plain'
    assert plain.content == b'ok'

    # boundary and error cases
    for wrong in (42, 'opener', object()):
        try:
            ClientConfig(opener=wrong)
        except TypeError as error:
            assert 'opener' in str(error), error
        else:
            raise AssertionError('non-callable opener must be rejected: %r' % (wrong,))
    ClientConfig(opener=None)
    ClientConfig()

    # every entry point goes through the injected opener
    entry_points = {
        'get': ('GET', lambda client, url, **kw: client.get(url, **kw)),
        'post': ('POST', lambda client, url, **kw: client.post(url, **kw)),
        'head': ('HEAD', lambda client, url, **kw: client.head(url, **kw)),
        'request': ('PATCH', lambda client, url, **kw: client.request('patch', url, **kw)),
    }
    for name, (method, call) in entry_points.items():
        log = []
        transports = []

        def table_opener(request, timeout=None):
            log.append((request, timeout))
            transports.append(Transport(200, {'Content-Type': 'text/plain; charset=utf-8'},
                                        'caf\u00e9'.encode('utf-8'), request.full_url))
            return transports[-1]

        client = HttpClient(ClientConfig(base_url='http://example.test/api', timeout=7,
                                         headers={'X-Token': 'abc'}, opener=table_opener))
        response = call(client, 'items', params={'q': 'a b', 'skip': None})
        request, timeout = log[-1]
        assert request.get_method() == method, name
        assert request.full_url == 'http://example.test/api/items?q=a+b', (name, request.full_url)
        assert header(request, 'X-Token') == 'abc', name
        assert header(request, 'Accept') == 'application/json', name
        assert timeout == 7, (name, timeout)
        assert response.status_code == 200 and response.text == 'caf\u00e9', name
        assert response.url == 'http://example.test/api/items?q=a+b', name
        assert response.closed is True and transports[-1].closed is True, name
        call(client, 'items', timeout=1.5)
        assert log[-1][1] == 1.5, name
        call(HttpClient(ClientConfig(opener=table_opener)), 'http://example.test/plain')
        assert log[-1][1] is None, name
        before = len(log)
        if method == 'HEAD':
            try:
                call(client, 'items', data=b'body')
            except ValueError:
                pass
            else:
                raise AssertionError('HEAD with a body must raise ValueError')
            assert len(log) == before, 'opener must not run for a rejected request'
        elif method != 'GET':
            call(client, 'items', json_body={'n': 1})
            request = log[-1][0]
            assert len(log) == before + 1, name
            assert request.data == b'{"n": 1}', name
            assert header(request, 'Content-Type') == 'application/json', name

        # failures raised by the opener keep the canonical mapping
        def refusing(request, timeout=None):
            raise URLError('connection refused')

        try:
            call(HttpClient(ClientConfig(opener=refusing)), 'http://example.test/x')
        except ClientError as error:
            assert 'connection refused' in str(error), (name, error)
            assert error.response is None, name
            assert isinstance(error.__cause__, URLError), name
        else:
            raise AssertionError('opener transport failure must raise ClientError: %s' % name)

        def unauthorized(request, timeout=None):
            raise HTTPError(request.full_url, 401, 'denied', {'Content-Type': 'text/plain'},
                            io.BytesIO(b'denied'))

        try:
            call(HttpClient(ClientConfig(opener=unauthorized)), 'http://example.test/x')
        except ClientError as error:
            assert error.response.status_code == 401, name
            assert error.response.content == b'denied', name
        else:
            raise AssertionError('HTTP error from the opener must raise ClientError: %s' % name)
        tolerant = call(HttpClient(ClientConfig(opener=unauthorized, raise_for_status=False)),
                        'http://example.test/x')
        assert tolerant.status_code == 401 and tolerant.content == b'denied', name

    print('future-1 ok')


if __name__ == '__main__':
    main()
