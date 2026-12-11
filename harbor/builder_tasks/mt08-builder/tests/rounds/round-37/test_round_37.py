def test_loopback_status_can_be_inspected():
    import pytest
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from threading import Thread
    from urlkit import ClientConfig, ClientError, HttpClient
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(422)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'invalid')
        def log_message(self, *args):
            return None
    server = HTTPServer(('127.0.0.1', 0), Handler)
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        url = 'http://127.0.0.1:%d/' % server.server_port
        response = HttpClient(ClientConfig(raise_for_status=False)).get(url)
        assert response.status_code == 422
        assert response.content == b'invalid'
        with pytest.raises(ClientError):
            HttpClient().get(url)
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
