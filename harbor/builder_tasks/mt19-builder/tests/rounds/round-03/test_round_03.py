def test_accept_ranges():
 from mediaforge import parse_accept
 assert parse_accept('application/json;q=0.25, text/*') == [('application/json',.25),('text/*',1.)]
