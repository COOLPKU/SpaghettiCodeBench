def test_round_39_public_behavior():
    import fluxslice
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread
    class Handler(BaseHTTPRequestHandler):
        bodies = []
        def do_POST(self):
            self.bodies.append(self.rfile.read(int(self.headers['Content-Length'])))
            self.send_response(204); self.end_headers()
        def log_message(self, *args): pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = Thread(target=server.serve_forever); thread.start()
    try:
        tables = fluxslice.parse_flux_csv('#datatype,string,string,string,string\n#group,false,false,false,false\n#default,,,,\n_measurement,_field,_value,host\nm,a,1,x\nm,b,2,x\n')
        source = tables[0].records[0].values.copy()
        points = fluxslice.TableList(tables).to_points()
        writer = fluxslice.WriteApi(fluxslice.HttpTransport(f'http://127.0.0.1:{server.server_port}/write'))
        writer.write_points(points)
        assert Handler.bodies == [b'm,host=x a="1"\nm,host=x b="2"\n']
        assert tables[0].records[0].values == source
    finally:
        server.shutdown(); thread.join(); server.server_close()
