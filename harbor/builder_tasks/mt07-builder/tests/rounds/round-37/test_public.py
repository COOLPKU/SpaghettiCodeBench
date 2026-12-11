def test_round_37_public_behavior():
    import fluxslice
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread
    class Handler(BaseHTTPRequestHandler):
        requests = []
        def do_POST(self):
            self.requests.append((self.command, self.path, self.rfile.read(int(self.headers['Content-Length']))))
            self.send_response(204); self.end_headers()
        def log_message(self, *args): pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = Thread(target=server.serve_forever); thread.start()
    try:
        transport = fluxslice.HttpTransport(f'http://127.0.0.1:{server.server_port}/write')
        transport.send(b'm v=2i\n')
        assert Handler.requests == [('POST', '/write', b'm v=2i\n')]
    finally:
        server.shutdown(); thread.join(); server.server_close()
    class BadHandler(BaseHTTPRequestHandler):
        def do_POST(self): self.send_error(400)
        def log_message(self, *args): pass
    bad = ThreadingHTTPServer(('127.0.0.1', 0), BadHandler)
    thread = Thread(target=bad.serve_forever); thread.start()
    try:
        import pytest
        with pytest.raises(fluxslice.TransportError):
            fluxslice.HttpTransport(f'http://127.0.0.1:{bad.server_port}/write').send(b'm v=2i\n')
    finally:
        bad.shutdown(); thread.join(); bad.server_close()
