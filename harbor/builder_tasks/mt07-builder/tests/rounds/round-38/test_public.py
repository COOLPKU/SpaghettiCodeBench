def test_round_38_public_behavior():
    import fluxslice
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread
    from urllib.parse import parse_qs, urlsplit
    class Handler(BaseHTTPRequestHandler):
        requests = []
        def do_POST(self):
            self.requests.append((self.path, self.rfile.read(int(self.headers['Content-Length']))))
            self.send_response(204); self.end_headers()
        def log_message(self, *args): pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = Thread(target=server.serve_forever); thread.start()
    try:
        transport = fluxslice.HttpTransport(f'http://127.0.0.1:{server.server_port}/write', bucket='a b', org='o', precision='ms')
        transport.send(b'm v=2i\n')
        path, body = Handler.requests[0]
        assert urlsplit(path).query == 'bucket=a+b&org=o&precision=ms'
        assert body == b'm v=2i\n'
    finally:
        server.shutdown(); thread.join(); server.server_close()
    class Reject(BaseHTTPRequestHandler):
        hits = 0
        def do_POST(self): type(self).hits += 1; self.send_response(204); self.end_headers()
        def log_message(self, *args): pass
    other = ThreadingHTTPServer(('127.0.0.1', 0), Reject)
    thread = Thread(target=other.serve_forever); thread.start()
    try:
        import pytest
        for kwargs in ({'org': 'o'}, {'bucket': 'b'}, {'precision': 'ms'}):
            with pytest.raises(ValueError):
                fluxslice.HttpTransport(f'http://127.0.0.1:{other.server_port}/write', **kwargs).send(b'm v=2i\n')
        assert Reject.hits == 0
    finally:
        other.shutdown(); thread.join(); other.server_close()
