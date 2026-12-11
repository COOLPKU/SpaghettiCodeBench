def test_head_through_loopback():
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from threading import Thread
    from urlkit import HttpClient
    seen = []
    class Handler(BaseHTTPRequestHandler):
        def do_HEAD(self):
            seen.append(self.command)
            self.send_response(200)
            self.send_header('X-Mode', 'head')
            self.end_headers()
        def log_message(self, *args):
            return None
    server = HTTPServer(('127.0.0.1', 0), Handler)
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        response = HttpClient().head('http://127.0.0.1:%d/' % server.server_port)
        assert response.status_code == 200
        assert response.headers['x-mode'] == 'head'
        assert seen == ['HEAD']
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
