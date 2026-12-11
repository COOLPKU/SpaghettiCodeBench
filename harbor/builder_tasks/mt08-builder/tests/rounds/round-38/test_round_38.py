def test_post_json_through_loopback():
    import json
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from threading import Thread
    from urlkit import HttpClient
    seen = []
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append((self.command, self.headers.get('Content-Type'),
                         self.rfile.read(int(self.headers['Content-Length']))))
            self.send_response(201)
            self.end_headers()
        def log_message(self, *args):
            return None
    server = HTTPServer(('127.0.0.1', 0), Handler)
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        response = HttpClient().post('http://127.0.0.1:%d/write' % server.server_port,
                                     json_body={'n': 1})
        assert response.status_code == 201
        assert seen[0][0] == 'POST'
        assert seen[0][1] == 'application/json'
        assert json.loads(seen[0][2]) == {'n': 1}
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
