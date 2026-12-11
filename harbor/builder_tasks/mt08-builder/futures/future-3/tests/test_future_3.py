import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest


class Loopback:
    """Real loopback server recording the headers and body that reach it."""

    def __init__(self):
        seen = self.seen = []

        class Handler(BaseHTTPRequestHandler):
            def _answer(self):
                length = int(self.headers.get('Content-Length') or 0)
                body = self.rfile.read(length) if length else b''
                seen.append((self.command, list(self.headers.items()), body))
                payload = b'ok'
                self.send_response(200)
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                if self.command != 'HEAD':
                    self.wfile.write(payload)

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


def wire(srv, name):
    return [value for key, value in srv.seen[-1][1] if key.lower() == name.lower()]


PLAIN = {
    'get': lambda client, url, **kw: client.get(url, **kw),
    'head': lambda client, url, **kw: client.head(url, **kw),
    'post': lambda client, url, **kw: client.post(url, **kw),
    'request': lambda client, url, **kw: client.request('patch', url, **kw),
}
BODY = {name: PLAIN[name] for name in ('post', 'request')}
METHODS = {'get': 'GET', 'head': 'HEAD', 'post': 'POST', 'request': 'PATCH'}

# (config headers, call headers, {header name: values on the wire})
PLAIN_TABLE = [
    ({'x-mode': 'cfg'}, {'X-Mode': 'call'}, {'x-mode': ['call']}),
    ({'X-MODE': 'cfg'}, {'x-mode': 'call'}, {'x-mode': ['call']}),
    ({'X-Mode': 'cfg'}, {'X-Mode': 'call'}, {'x-mode': ['call']}),
    ({'x-mode': 'cfg'}, None, {'x-mode': ['cfg']}),
    ({}, {'X-Mode': 'call'}, {'x-mode': ['call']}),
    ({'x-a': '1', 'X-B': '2'}, {'X-A': '9', 'x-c': '3'},
     {'x-a': ['9'], 'x-b': ['2'], 'x-c': ['3']}),
    ({}, None, {'accept': ['application/json']}),
    ({'accept': 'text/plain'}, None, {'accept': ['text/plain']}),
    ({'ACCEPT': 'text/plain'}, None, {'accept': ['text/plain']}),
    ({}, {'accept': 'text/csv'}, {'accept': ['text/csv']}),
    ({'Accept': 'text/plain'}, {'ACCEPT': 'text/csv'}, {'accept': ['text/csv']}),
    ({'accept': 'text/plain'}, {'Accept': 'text/csv'}, {'accept': ['text/csv']}),
    ({'user-agent': 'cfg/1'}, None, {'user-agent': ['cfg/1']}),
    ({'User-Agent': 'cfg/1'}, {'USER-AGENT': 'call/2'}, {'user-agent': ['call/2']}),
    ({}, {'user-agent': 'call/2'}, {'user-agent': ['call/2']}),
]

# (config headers, call headers, Content-Type values on the wire)
JSON_TABLE = [
    ({}, None, ['application/json']),
    ({'content-type': 'application/vnd.x+json'}, None, ['application/vnd.x+json']),
    ({'CONTENT-TYPE': 'application/vnd.x+json'}, None, ['application/vnd.x+json']),
    ({}, {'content-type': 'application/vnd.y+json'}, ['application/vnd.y+json']),
    ({}, {'Content-TYPE': 'application/vnd.y+json'}, ['application/vnd.y+json']),
    ({'Content-Type': 'a/b'}, {'content-type': 'c/d'}, ['c/d']),
    ({'content-type': 'a/b'}, {'Content-Type': 'c/d'}, ['c/d']),
]

DUPLICATE_NAMES = ({'x-id': '1', 'X-ID': '2'}, {'Accept': 'a/b', 'ACCEPT': 'c/d'},
                   {'a': '1', 'b': '2', 'B': '3'})


@pytest.mark.parametrize('verb', sorted(PLAIN))
def test_header_names_merge_case_insensitively(srv, verb):
    from urlkit import ClientConfig, HttpClient
    call = PLAIN[verb]
    for config_headers, call_headers, expected in PLAIN_TABLE:
        config_before = dict(config_headers)
        call_before = None if call_headers is None else dict(call_headers)
        client = HttpClient(ClientConfig(headers=config_headers))
        kwargs = {} if call_headers is None else {'headers': call_headers}
        response = call(client, srv.base + '/h', **kwargs)
        assert response.status_code == 200
        assert srv.seen[-1][0] == METHODS[verb]
        where = (verb, config_headers, call_headers, srv.seen[-1][1])
        for header, values in expected.items():
            assert wire(srv, header) == values, (header, where)
        assert config_headers == config_before, 'config mapping mutated'
        assert call_headers == call_before, 'call mapping mutated'
        for key, value in config_before.items():
            assert client.config.headers[key] == value, where


@pytest.mark.parametrize('verb', sorted(BODY))
def test_json_body_content_type_default_respects_any_spelling(srv, verb):
    from urlkit import ClientConfig, HttpClient
    call = BODY[verb]
    for config_headers, call_headers, expected in JSON_TABLE:
        kwargs = {'json_body': {'n': 1}}
        if call_headers is not None:
            kwargs['headers'] = call_headers
        call(HttpClient(ClientConfig(headers=config_headers)), srv.base + '/j', **kwargs)
        where = (verb, config_headers, call_headers, srv.seen[-1][1])
        assert srv.seen[-1][0] == METHODS[verb]
        assert wire(srv, 'content-type') == expected, where
        assert wire(srv, 'accept') == ['application/json'], where
        assert json.loads(srv.seen[-1][2]) == {'n': 1}, where


@pytest.mark.parametrize('verb', sorted(BODY))
def test_supplied_content_type_is_the_only_one_for_data_bodies(srv, verb):
    from urlkit import ClientConfig, HttpClient
    call = BODY[verb]
    for body in ('plain text', b'\x00\x01 raw'):
        for config_headers, call_headers in (
                ({'content-type': 'text/plain'}, None),
                ({}, {'CONTENT-TYPE': 'text/plain'}),
                ({'Content-Type': 'x/y'}, {'content-type': 'text/plain'})):
            kwargs = {'data': body}
            if call_headers is not None:
                kwargs['headers'] = call_headers
            call(HttpClient(ClientConfig(headers=config_headers)), srv.base + '/d', **kwargs)
            where = (verb, body, config_headers, call_headers, srv.seen[-1][1])
            assert wire(srv, 'content-type') == ['text/plain'], where
            sent = body.encode('utf-8') if isinstance(body, str) else body
            assert srv.seen[-1][2] == sent, where


@pytest.mark.parametrize('names', DUPLICATE_NAMES)
def test_duplicate_names_in_config_are_rejected(names):
    from urlkit import ClientConfig
    assert ClientConfig(headers={'x-id': '1', 'y-id': '2'}) is not None
    with pytest.raises(ValueError):
        ClientConfig(headers=names)


@pytest.mark.parametrize('verb', sorted(PLAIN))
def test_duplicate_names_in_call_are_rejected_before_sending(srv, verb):
    from urlkit import ClientConfig, HttpClient
    call = PLAIN[verb]
    client = HttpClient(ClientConfig(headers={'x-id': 'cfg'}))
    call(client, srv.base + '/e', headers={'X-ID': 'call'})
    assert wire(srv, 'x-id') == ['call']
    for names in ({'x-id': '1', 'X-ID': '2'}, {'Content-Type': 'a/b', 'content-type': 'c/d'}):
        count = len(srv.seen)
        with pytest.raises(ValueError):
            call(client, srv.base + '/e', headers=names)
        assert len(srv.seen) == count, 'nothing may be sent'


@pytest.mark.parametrize('verb', sorted(PLAIN))
def test_non_mapping_call_headers_still_raise_type_error(srv, verb):
    from urlkit import HttpClient
    count = len(srv.seen)
    with pytest.raises(TypeError):
        PLAIN[verb](HttpClient(), srv.base + '/e', headers='X-Token')
    assert len(srv.seen) == count


def test_config_headers_keep_given_spelling_and_stay_read_only():
    from urlkit import ClientConfig
    source = {'x-Token': 'one'}
    config = ClientConfig(headers=source)
    source['x-Token'] = 'changed'
    assert config.headers['x-Token'] == 'one'
    with pytest.raises(TypeError):
        config.headers['x-Token'] = 'two'
