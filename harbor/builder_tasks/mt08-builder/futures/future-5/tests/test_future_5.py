import io
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlsplit

import pytest


class Loopback:
    def __init__(self):
        class Handler(BaseHTTPRequestHandler):
            def _answer(self):
                length = int(self.headers.get('Content-Length') or 0)
                if length:
                    self.rfile.read(length)
                path = self.path.split('?')[0]
                location = None
                if path == '/hop':
                    status, body, location = 302, b'moved', '/gone'
                elif path == '/boom':
                    status, body = 500, b'boom'
                elif path == '/badjson':
                    status, body = 200, b'{nope'
                elif path == '/ok':
                    status, body = 200, b'ok'
                else:
                    status, body = 404, b'gone'
                self.send_response(status)
                if location:
                    self.send_header('Location', location)
                self.send_header('Content-Type', 'text/plain')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                if self.command != 'HEAD':
                    self.wfile.write(body)

            do_GET = do_POST = do_HEAD = do_PATCH = do_DELETE = _answer

            def log_message(self, *args):
                return None

        self.server = HTTPServer(('127.0.0.1', 0), Handler)
        self.thread = Thread(target=self.server.serve_forever)
        self.thread.start()
        self.base = 'http://127.0.0.1:%d' % self.server.server_port

    def close(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()


@pytest.fixture(scope='module')
def srv():
    server = Loopback()
    yield server
    server.close()


CALLS = {
    'get': ('GET', lambda client, url, **kw: client.get(url, **kw)),
    'post': ('POST', lambda client, url, **kw: client.post(url, **kw)),
    'head': ('HEAD', lambda client, url, **kw: client.head(url, **kw)),
    'request-patch': ('PATCH', lambda client, url, **kw: client.request('patch', url, json_body={'n': 1}, **kw)),
    'request-delete': ('DELETE', lambda client, url, **kw: client.request('delete', url, **kw)),
}
VERBS = sorted(CALLS)


def failure(verb, client, url, **kwargs):
    from urlkit import ClientError
    try:
        CALLS[verb][1](client, url, **kwargs)
    except ClientError as error:
        return error
    raise AssertionError('expected ClientError for %s' % url)


def closed_port():
    sock = socket.socket()
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def same_url(actual, expected):
    left, right = urlsplit(actual), urlsplit(expected)
    return ((left.scheme, left.netloc, left.path, left.fragment) ==
            (right.scheme, right.netloc, right.path, right.fragment)
            and sorted(parse_qsl(left.query, keep_blank_values=True)) ==
            sorted(parse_qsl(right.query, keep_blank_values=True)))


@pytest.mark.parametrize('verb', VERBS)
def test_http_status_failure_reports_method_and_url(srv, verb):
    from urlkit import HttpClient
    method = CALLS[verb][0]
    error = failure(verb, HttpClient(), srv.base + '/gone')
    assert error.response is not None and error.response.status_code == 404, verb
    assert error.method == method, (verb, error.method)
    assert error.request_url == srv.base + '/gone', (verb, error.request_url)
    if method != 'HEAD':
        assert error.response.content == b'gone', verb


@pytest.mark.parametrize('verb', VERBS)
def test_request_url_is_the_url_that_was_sent(srv, verb):
    from urlkit import ClientConfig, HttpClient
    method = CALLS[verb][0]
    error = failure(verb, HttpClient(), srv.base + '/boom?x=1', params={'limit': 2, 'skip': None})
    assert error.response.status_code == 500, verb
    assert error.method == method, verb
    assert same_url(error.request_url, srv.base + '/boom?x=1&limit=2'), (verb, error.request_url)
    error = failure(verb, HttpClient(ClientConfig(base_url=srv.base + '/api')), 'items',
                    params={'q': 'a b'})
    assert error.method == method, verb
    assert same_url(error.request_url, srv.base + '/api/items?q=a+b'), (verb, error.request_url)


@pytest.mark.parametrize('verb', VERBS)
def test_followed_redirect_keeps_the_original_request_url(srv, verb):
    from urlkit import HttpClient
    method = CALLS[verb][0]
    error = failure(verb, HttpClient(), srv.base + '/hop')
    assert error.method == method, verb
    assert error.request_url == srv.base + '/hop', (verb, error.request_url)
    # urllib follows the redirect for GET, POST and HEAD, not for PATCH/DELETE
    assert error.response.status_code == (404 if method in ('GET', 'POST', 'HEAD') else 302), verb


@pytest.mark.parametrize('verb', VERBS)
def test_unfollowed_redirect_reports_the_request(srv, verb):
    from urlkit import ClientConfig, HttpClient
    error = failure(verb, HttpClient(ClientConfig(follow_redirects=False)), srv.base + '/hop')
    assert error.response.status_code == 302, verb
    assert error.method == CALLS[verb][0] and error.request_url == srv.base + '/hop', verb


@pytest.mark.parametrize('verb', VERBS)
def test_transport_failure_reports_the_request(srv, verb):
    from urlkit import ClientConfig, HttpClient
    method = CALLS[verb][0]
    url = 'http://127.0.0.1:%d/x' % closed_port()
    error = failure(verb, HttpClient(), url)
    assert error.response is None, verb
    assert error.method == method and error.request_url == url, (verb, error.method, error.request_url)
    assert isinstance(error.__cause__, URLError), verb
    error = failure(verb, HttpClient(ClientConfig(follow_redirects=False)), url, params={'a': 1})
    assert error.response is None and error.method == method, verb
    assert error.request_url == url + '?a=1', (verb, error.request_url)


@pytest.mark.parametrize('verb', VERBS)
def test_transport_level_failures_through_the_urlopen_seam(monkeypatch, verb):
    import urlkit
    from urlkit import ClientConfig, HttpClient
    method = CALLS[verb][0]

    def refuse(request, timeout=None):
        raise URLError('connection refused')

    monkeypatch.setattr(urlkit, 'urlopen', refuse)
    error = failure(verb, HttpClient(), 'http://example.test/x', params={'q': 1})
    assert 'connection refused' in str(error), verb
    assert error.response is None, verb
    assert error.method == method, verb
    assert error.request_url == 'http://example.test/x?q=1', (verb, error.request_url)

    def http_error(request, timeout=None):
        raise HTTPError(request.full_url, 422, 'invalid', {'Content-Type': 'text/plain'},
                        io.BytesIO(b'bad payload'))

    monkeypatch.setattr(urlkit, 'urlopen', http_error)
    error = failure(verb, HttpClient(), 'http://example.test/y')
    assert error.response.status_code == 422, verb
    assert error.response.content == b'bad payload', verb
    assert error.method == method, verb
    assert error.request_url == 'http://example.test/y', (verb, error.request_url)
    tolerant = HttpClient(ClientConfig(raise_for_status=False)).get('http://example.test/y')
    assert tolerant.status_code == 422


@pytest.mark.parametrize('verb', VERBS)
def test_success_and_tolerant_modes_raise_nothing(srv, verb):
    from urlkit import ClientConfig, HttpClient
    call = CALLS[verb][1]
    response = call(HttpClient(ClientConfig(raise_for_status=False)), srv.base + '/gone')
    assert response.status_code == 404, verb
    assert call(HttpClient(), srv.base + '/ok').status_code == 200, verb


def test_malformed_json_is_not_a_failed_request(srv):
    from urlkit import ClientError, HttpClient
    for verb in ('get', 'post', 'request-patch'):
        response = CALLS[verb][1](HttpClient(), srv.base + '/badjson')
        with pytest.raises(ClientError) as caught:
            response.json()
        assert caught.value.response is response, verb
        assert caught.value.method is None and caught.value.request_url is None, verb


def test_context_is_per_call(srv):
    from urlkit import HttpClient
    client = HttpClient()
    first = failure('get', client, srv.base + '/gone')
    second = failure('post', client, srv.base + '/boom')
    assert (first.method, first.request_url) == ('GET', srv.base + '/gone')
    assert (second.method, second.request_url) == ('POST', srv.base + '/boom')
