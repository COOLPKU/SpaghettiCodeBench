def test_28():
 from mediaforge import error_response
 assert error_response("bad")[0] == 400
 assert error_response('x') == (400, {'Content-Type':'application/json'}, b'{"error":"x"}')
