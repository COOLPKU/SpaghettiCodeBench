def test_9():
 from mediaforge import accepts_json
 assert accepts_json('application/problem+json')
 assert not accepts_json('text/plain')
