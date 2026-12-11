def test_format_round_trip():
 from mediaforge import format_content_type,parse_content_type
 assert parse_content_type(format_content_type('Text/Plain', {'x':'a;b'})) == ('text/plain',{'x':'a;b'})
