def test_11():
 from mediaforge import require_response_type
 assert require_response_type(['application/json'],'*/*') == 'application/json'
 import pytest
 with pytest.raises(ValueError): require_response_type(['text/plain'], 'application/json')
