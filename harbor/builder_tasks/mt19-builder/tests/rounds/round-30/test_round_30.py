def test_charset():
 from mediaforge import content_type_charset
 import pytest
 assert content_type_charset('application/json; charset=UTF8') == 'utf-8'
 with pytest.raises(LookupError): content_type_charset('text/plain; charset=unknown-codec')
 assert content_type_charset('text/plain') == 'utf-8'
