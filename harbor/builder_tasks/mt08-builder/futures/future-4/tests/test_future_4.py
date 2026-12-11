import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest


class Loopback:
    """Real loopback server: /size/<status>/<bytes> and /moved/<302-body-bytes>/<bytes>."""

    def __init__(self):
        class Handler(BaseHTTPRequestHandler):
            def _answer(self):
                length = int(self.headers.get('Content-Length') or 0)
                if length:
                    self.rfile.read(length)
                size = re.fullmatch(r'/size/(\d+)/(\d+)', self.path)
                moved = re.fullmatch(r'/moved/(\d+)/(\d+)', self.path)
                if size:
                    status, count = int(size.group(1)), int(size.group(2))
                    body = b'x' * count
                    self.send_response(status)
                elif moved:
                    body = b'm' * int(moved.group(1))
                    self.send_response(302)
                    self.send_header('Location', '/size/200/' + moved.group(2))
                else:
                    body = b''
                    self.send_response(404)
                self.send_header('Content-Type', 'text/plain')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                if self.command != 'HEAD':
                    self.wfile.write(body)

            do_GET = do_POST = do_HEAD = do_PATCH = _answer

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
    'get': lambda client, url: client.get(url),
    'post': lambda client, url: client.post(url, data=b'q'),
    'head': lambda client, url: client.head(url),
    'request': lambda client, url: client.request('patch', url, json_body={'n': 1}),
}
VERBS = sorted(CALLS)
LIMIT = 5


def outcome(verb, url, **options):
    from urlkit import ClientConfig, ClientError, HttpClient
    limit = options.pop('limit', LIMIT)
    client = HttpClient(ClientConfig(max_response_bytes=limit, **options))
    try:
        return CALLS[verb](client, url), None
    except ClientError as error:
        return None, error


@pytest.mark.parametrize('verb', VERBS)
def test_success_bodies_at_and_over_the_limit(srv, verb):
    head = verb == 'head'
    response, error = outcome(verb, srv.base + '/size/200/5')
    assert error is None and response.status_code == 200, (verb, error)
    assert response.content == (b'' if head else b'x' * 5), verb
    assert response.closed is True
    response, error = outcome(verb, srv.base + '/size/200/6')
    if head:
        assert error is None and response.content == b'', verb
    else:
        assert response is None and error.response is None, verb
    response, error = outcome(verb, srv.base + '/size/201/60')
    if not head:
        assert response is None and error.response is None, verb
    response, error = outcome(verb, srv.base + '/size/200/0', limit=0)
    assert error is None and response.content == b'', verb
    response, error = outcome(verb, srv.base + '/size/200/1', limit=0)
    if head:
        assert error is None, verb
    else:
        assert response is None and error.response is None, verb


@pytest.mark.parametrize('verb', VERBS)
def test_http_errors_within_the_limit_behave_as_before(srv, verb):
    head = verb == 'head'
    response, error = outcome(verb, srv.base + '/size/404/5')
    assert response is None and error is not None, verb
    assert error.response.status_code == 404, verb
    assert error.response.content == (b'' if head else b'x' * 5), verb
    response, error = outcome(verb, srv.base + '/size/422/3', raise_for_status=False)
    assert error is None and response.status_code == 422, verb
    assert response.content == (b'' if head else b'x' * 3), verb


@pytest.mark.parametrize('verb', VERBS)
@pytest.mark.parametrize('status', [404, 500])
@pytest.mark.parametrize('raise_for_status', [True, False])
def test_oversized_http_error_bodies_replace_the_status_error(srv, verb, status, raise_for_status):
    response, error = outcome(verb, srv.base + '/size/%d/6' % status,
                              raise_for_status=raise_for_status)
    where = (verb, status, raise_for_status)
    if verb == 'head':
        # a HEAD response has no body, so the usual status handling applies
        assert (error is not None) == raise_for_status, where
        if error is not None:
            assert error.response.status_code == status, where
        else:
            assert response.status_code == status, where
    else:
        assert response is None, where
        assert error is not None and error.response is None, where


@pytest.mark.parametrize('verb', ['get', 'post'])
def test_followed_redirect_limits_the_final_response(srv, verb):
    response, error = outcome(verb, srv.base + '/moved/2/5')
    assert error is None and response.status_code == 200, verb
    assert response.content == b'x' * 5, verb
    response, error = outcome(verb, srv.base + '/moved/2/6')
    assert response is None and error.response is None, verb


@pytest.mark.parametrize('verb', VERBS)
def test_unfollowed_redirect_limits_its_own_body(srv, verb):
    response, error = outcome(verb, srv.base + '/moved/3/60', follow_redirects=False)
    assert response is None and error.response.status_code == 302, verb
    if verb != 'head':
        for raise_for_status in (True, False):
            response, error = outcome(verb, srv.base + '/moved/6/5', follow_redirects=False,
                                      raise_for_status=raise_for_status)
            assert response is None and error.response is None, (verb, raise_for_status)


@pytest.mark.parametrize('verb', VERBS)
def test_without_a_limit_nothing_changes(srv, verb):
    from urlkit import ClientConfig, HttpClient
    for config in (ClientConfig(), ClientConfig(max_response_bytes=None),
                   ClientConfig(max_response_bytes=10 ** 9)):
        response = CALLS[verb](HttpClient(config), srv.base + '/size/200/100000')
        assert response.status_code == 200, verb
        assert len(response.content) == (0 if verb == 'head' else 100000), verb


@pytest.mark.parametrize('verb', VERBS)
def test_client_stays_usable_after_a_refused_response(srv, verb):
    from urlkit import ClientConfig, ClientError, HttpClient
    client = HttpClient(ClientConfig(max_response_bytes=LIMIT))
    if verb != 'head':
        with pytest.raises(ClientError):
            CALLS[verb](client, srv.base + '/size/200/50')
    again = CALLS[verb](client, srv.base + '/size/200/2')
    assert again.status_code == 200, verb


@pytest.mark.parametrize('wrong', [True, False, 1.0, 2.5, '5', [5], (5,), object()])
def test_limit_must_be_a_real_int(wrong):
    from urlkit import ClientConfig
    assert ClientConfig(max_response_bytes=5) is not None
    with pytest.raises(TypeError):
        ClientConfig(max_response_bytes=wrong)


@pytest.mark.parametrize('negative', [-1, -100])
def test_negative_limit_is_rejected(negative):
    from urlkit import ClientConfig
    assert ClientConfig(max_response_bytes=0) is not None
    with pytest.raises(ValueError):
        ClientConfig(max_response_bytes=negative)


def test_valid_limits_keep_the_configuration_immutable():
    from urlkit import ClientConfig
    for good in (None, 0, 1, 5, 10 ** 12):
        assert ClientConfig(max_response_bytes=good) is not None
    config = ClientConfig(max_response_bytes=3)
    with pytest.raises(Exception):
        config.base_url = 'http://elsewhere.test'
    assert config.base_url == ''


class Transport:
    """Opened-transport stand-in that records closing and honors a read size."""

    def __init__(self, body, status=200):
        self.status = status
        self.headers = {'Content-Type': 'text/plain'}
        self._body = body
        self.closed = False

    def read(self, amount=-1):
        if amount is None or amount < 0:
            return self._body
        return self._body[:amount]

    def geturl(self):
        return 'http://example.test/'

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True
        return None


@pytest.mark.parametrize('verb', ['get', 'post', 'request'])
def test_transport_is_closed_when_the_limit_is_exceeded(monkeypatch, verb):
    import urlkit
    from urlkit import ClientConfig, ClientError, HttpClient
    transports = []

    def fake(request, timeout=None):
        transports.append(Transport(b'0123456789'))
        return transports[-1]

    monkeypatch.setattr(urlkit, 'urlopen', fake)
    with pytest.raises(ClientError) as caught:
        CALLS[verb](HttpClient(ClientConfig(max_response_bytes=9)), 'http://example.test/')
    assert caught.value.response is None
    assert transports[-1].closed is True
    response = CALLS[verb](HttpClient(ClientConfig(max_response_bytes=10)), 'http://example.test/')
    assert response.content == b'0123456789' and response.closed is True
    assert transports[-1].closed is True
