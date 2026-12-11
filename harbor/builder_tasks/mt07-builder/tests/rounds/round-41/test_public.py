def test_round_41_public_behavior():
    import fluxslice
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread
    class Handler(BaseHTTPRequestHandler):
        statuses = [503, 204]
        bodies = []
        def do_POST(self):
            type(self).bodies.append(self.rfile.read(int(self.headers['Content-Length'])))
            self.send_response(type(self).statuses.pop(0)); self.end_headers()
        def log_message(self, *args): pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = Thread(target=server.serve_forever); thread.start()
    try:
        writer = fluxslice.WriteApi(fluxslice.HttpTransport(f'http://127.0.0.1:{server.server_port}/write'), batch_size=2)
        writer.write(fluxslice.Point('m').field('v', 2))
        import pytest
        with pytest.raises(fluxslice.TransportError): writer.close()
        writer.close(); writer.close()
        assert Handler.bodies == [b'm v=2i\n', b'm v=2i\n']
        with pytest.raises(RuntimeError): writer.write(fluxslice.Point('n').field('v', 3))
    finally:
        server.shutdown(); thread.join(); server.server_close()
