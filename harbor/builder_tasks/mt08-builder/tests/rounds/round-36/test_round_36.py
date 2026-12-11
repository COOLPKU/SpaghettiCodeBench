def test_loopback_redirect_can_be_refused():
    import pytest
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from threading import Thread
    from urlkit import ClientConfig, ClientError, HttpClient
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/start':
                self.send_response(302)
                self.send_header('Location', '/final')
                self.end_headers()
            else:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'final')
        def log_message(self, *args):
            return None
    server = HTTPServer(('127.0.0.1', 0), Handler)
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        url = 'http://127.0.0.1:%d/start' % server.server_port
        with pytest.raises(ClientError) as caught:
            HttpClient(ClientConfig(follow_redirects=False)).get(url)
        assert caught.value.response.status_code == 302
        followed = HttpClient().get(url)
        assert followed.status_code == 200
        assert followed.content == b'final'
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
