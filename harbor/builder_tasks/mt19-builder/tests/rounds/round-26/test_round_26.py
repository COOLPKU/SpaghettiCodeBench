def test_registry_pipeline_26():
 from mediaforge import SchemaRegistry, parse_json_request
 r=SchemaRegistry(); r.register("A",{"type":"object"})
 assert parse_json_request(b"{}", "application/json", r, "A") == {}
 import pytest
 with pytest.raises(ValueError): parse_json_request(b'{}', 'text/plain', r, 'A')
 with pytest.raises(ValueError): parse_json_request(b'{', 'application/json', r, 'A')
