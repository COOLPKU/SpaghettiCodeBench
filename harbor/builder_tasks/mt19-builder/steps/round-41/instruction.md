# Round 41: Decode a JSON value independently

Add parse_json_value(text), returning the standard-library decoded JSON value for any valid JSON top-level type.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_parse_json_value_scalars():
 from mediaforge import parse_json_value
 assert parse_json_value('null') is None
 assert parse_json_value('[1,true]') == [1,True]

The following additional probe is part of the same round behavior:
- assert parse_json_value('true') is True; import pytest; with pytest.raises(ValueError): parse_json_value('{')

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert parse_json_value('null') is None
- assert parse_json_value('[1,true]') == [1,True]

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
