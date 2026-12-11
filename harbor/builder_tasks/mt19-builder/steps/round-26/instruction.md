# Round 26: Decode JSON request body

Add parse_json_request(body, content_type, registry, schema_name): reject non-JSON media, decode str/bytes as UTF-8 JSON, validate against the named schema, and return the decoded value. Invalid JSON and schema violations raise ValueError.
Add parse_json_request(body, content_type, registry, schema_name): dispatch accepted JSON, decode UTF-8 JSON and validate.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_registry_pipeline_26():
 from mediaforge import SchemaRegistry, parse_json_request
 r=SchemaRegistry(); r.register("A",{"type":"object"})
 assert parse_json_request(b"{}", "application/json", r, "A") == {}

The following additional probe is part of the same round behavior:
- import pytest; with pytest.raises(ValueError): parse_json_request(b'{}', 'text/plain', r, 'A'); with pytest.raises(ValueError): parse_json_request(b'{', 'application/json', r, 'A')

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert parse_json_request(b"{}", "application/json", r, "A") == {}

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
