def test_suffix():
 from mediaforge import media_type_suffix
 assert media_type_suffix('application/vnd.x+json') == 'json'
 assert media_type_suffix('application/json') is None
