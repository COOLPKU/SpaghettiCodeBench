from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from urllib.parse import parse_qsl, urlsplit

import pytest


class Loopback:
    """Real loopback server that records the request target of every call."""

    def __init__(self):
        seen = self.seen = []

        class Handler(BaseHTTPRequestHandler):
            def _answer(self):
                seen.append((self.command, self.path))
                length = int(self.headers.get('Content-Length') or 0)
                if length:
                    self.rfile.read(length)
                body = b'ok'
                self.send_response(200)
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
    'get': lambda client, url, **kw: client.get(url, **kw),
    'post': lambda client, url, **kw: client.post(url, **kw),
    'head': lambda client, url, **kw: client.head(url, **kw),
    'request': lambda client, url, **kw: client.request('patch', url, **kw),
}
METHODS = {'get': 'GET', 'post': 'POST', 'head': 'HEAD', 'request': 'PATCH'}
VERBS = sorted(CALLS)


def pairs_of(target):
    return sorted(parse_qsl(urlsplit(target).query, keep_blank_values=True))


# (defaults, url suffix, call params, expected decoded pairs)
TABLE = [
    ({'limit': 10, 'tag': ['a', 'b']}, '/items', None,
     [('limit', '10'), ('tag', 'a'), ('tag', 'b')]),
    ({'limit': 10, 'tag': ['a', 'b']}, '/items', {},
     [('limit', '10'), ('tag', 'a'), ('tag', 'b')]),
    ({'limit': 10, 'tag': ['a', 'b']}, '/items', {'limit': 5},
     [('limit', '5'), ('tag', 'a'), ('tag', 'b')]),
    ({'limit': 10, 'tag': ['a', 'b']}, '/items', {'limit': None},
     [('tag', 'a'), ('tag', 'b')]),
    ({'limit': 10, 'tag': ['a', 'b']}, '/items', {'tag': ['z']},
     [('limit', '10'), ('tag', 'z')]),
    ({'limit': 10, 'tag': ('a', 'b')}, '/items?limit=7', None,
     [('limit', '7'), ('tag', 'a'), ('tag', 'b')]),
    ({'limit': 10}, '/items?org=acme', {'extra': 'x y'},
     [('extra', 'x y'), ('limit', '10'), ('org', 'acme')]),
    ({'q': 'a b&c=d', 'flag': '', 'n': 3, 'skip': None}, '/items', {'k': None, 'm': 'v'},
     [('flag', ''), ('m', 'v'), ('n', '3'), ('q', 'a b&c=d')]),
    ({'q': 'caf\u00e9'}, '/items?q=', None, [('q', '')]),
]


@pytest.mark.parametrize('verb', VERBS)
def test_defaults_join_every_entry_point(srv, verb):
    from urlkit import ClientConfig, HttpClient
    call = CALLS[verb]
    for defaults, suffix, params, expected in TABLE:
        before = None if params is None else dict(params)
        client = HttpClient(ClientConfig(default_params=defaults))
        kwargs = {} if params is None else {'params': params}
        response = call(client, srv.base + suffix, **kwargs)
        method, target = srv.seen[-1]
        where = (verb, defaults, suffix, params, target)
        assert method == METHODS[verb], where
        assert response.status_code == 200, where
        assert urlsplit(target).path == urlsplit(suffix).path, where
        assert pairs_of(target) == expected, where
        assert pairs_of(response.url) == expected, (where, response.url)
        assert urlsplit(response.url).path == urlsplit(suffix).path, where
        assert params is None or params == before, 'call params mutated'


@pytest.mark.parametrize('verb', VERBS)
def test_defaults_apply_after_base_url_join(srv, verb):
    from urlkit import ClientConfig, HttpClient
    client = HttpClient(ClientConfig(base_url=srv.base + '/api',
                                     default_params={'v': '2', 'tag': ['a']}))
    CALLS[verb](client, 'items', params={'a': 1})
    method, target = srv.seen[-1]
    assert urlsplit(target).path == '/api/items', (verb, target)
    assert pairs_of(target) == [('a', '1'), ('tag', 'a'), ('v', '2')], (verb, target)


@pytest.mark.parametrize('verb', VERBS)
def test_without_defaults_the_url_is_unchanged(srv, verb):
    from urlkit import ClientConfig, HttpClient
    call = CALLS[verb]
    for config in (ClientConfig(), ClientConfig(default_params=None),
                   ClientConfig(default_params={}),
                   ClientConfig(default_params={'skip': None, 'none': []})):
        call(HttpClient(config), srv.base + '/plain')
        assert srv.seen[-1][1] == '/plain', (verb, srv.seen[-1])
    call(HttpClient(ClientConfig(default_params=None)), srv.base + '/plain',
         params={'limit': 2})
    assert srv.seen[-1][1] == '/plain?limit=2', (verb, srv.seen[-1])
    call(HttpClient(), srv.base + '/plain?org=acme', params={'q': 'a b&c'})
    assert pairs_of(srv.seen[-1][1]) == [('org', 'acme'), ('q', 'a b&c')]


@pytest.mark.parametrize('verb', VERBS)
def test_a_call_never_changes_later_requests(srv, verb):
    from urlkit import ClientConfig, HttpClient
    call = CALLS[verb]
    client = HttpClient(ClientConfig(default_params={'limit': 10, 'tag': ['a']}))
    call(client, srv.base + '/x', params={'limit': None, 'tag': ['b']})
    assert pairs_of(srv.seen[-1][1]) == [('tag', 'b')], (verb, srv.seen[-1])
    call(client, srv.base + '/x')
    assert pairs_of(srv.seen[-1][1]) == [('limit', '10'), ('tag', 'a')], (verb, srv.seen[-1])


@pytest.mark.parametrize('verb', VERBS)
def test_invalid_call_params_are_rejected_before_sending(srv, verb):
    from urlkit import ClientConfig, HttpClient
    call = CALLS[verb]
    for config in (ClientConfig(), ClientConfig(default_params={'limit': 10})):
        count = len(srv.seen)
        with pytest.raises(TypeError):
            call(HttpClient(config), srv.base + '/x', params='limit=1')
        assert len(srv.seen) == count, verb


def test_defaults_are_snapshotted_at_construction(srv):
    from urlkit import ClientConfig, HttpClient
    source = {'a': '1', 'tag': ['x']}
    config = ClientConfig(default_params=source)
    source['a'] = '2'
    source['tag'].append('y')
    source['new'] = 'n'
    for verb in VERBS:
        CALLS[verb](HttpClient(config), srv.base + '/snap')
        assert pairs_of(srv.seen[-1][1]) == [('a', '1'), ('tag', 'x')], (verb, srv.seen[-1])
    with pytest.raises(Exception):
        config.base_url = 'http://elsewhere.test'
    assert config.base_url == ''


@pytest.mark.parametrize('wrong', ['limit=1', [('limit', '1')], ['limit'], 7, 1.5, ('a', 'b')])
def test_non_mapping_defaults_are_rejected(wrong):
    from urlkit import ClientConfig
    assert ClientConfig(default_params={'limit': 1}) is not None
    with pytest.raises(TypeError):
        ClientConfig(default_params=wrong)


def test_empty_defaults_are_accepted_and_responses_stay_buffered(srv):
    from urlkit import ClientConfig, HttpClient
    for good in (None, {}):
        assert ClientConfig(default_params=good) is not None
    response = HttpClient(ClientConfig(default_params={'limit': 1})).get(srv.base + '/ok')
    assert response.content == b'ok' and response.text == 'ok' and response.closed is True
