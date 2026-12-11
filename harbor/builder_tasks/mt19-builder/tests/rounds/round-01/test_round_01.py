def test_parse_content_type():
 from mediaforge import parse_content_type
 assert parse_content_type('Text/Plain; Charset="UTF-8"') == ('text/plain', {'charset':'UTF-8'})
