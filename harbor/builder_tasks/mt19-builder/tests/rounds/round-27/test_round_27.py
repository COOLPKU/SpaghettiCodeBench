def test_27():
 from mediaforge import make_json_response
 assert make_json_response({"ok":True},"application/json")[1] == b"{\"ok\":true}"
 import pytest
 with pytest.raises(ValueError): make_json_response({}, 'text/plain')
