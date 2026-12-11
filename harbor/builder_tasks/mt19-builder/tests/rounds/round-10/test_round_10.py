def test_10():
 from mediaforge import require_request_media_type
 assert require_request_media_type({'Content-Type':'application/json'},['application/json']) == 'application/json'
 import pytest
 with pytest.raises(ValueError): require_request_media_type({}, ['application/json'])
