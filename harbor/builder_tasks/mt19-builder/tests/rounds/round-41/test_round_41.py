def test_parse_json_value_scalars():
 from mediaforge import parse_json_value
 assert parse_json_value('null') is None
 assert parse_json_value('[1,true]') == [1,True]
 assert parse_json_value('true') is True
 import pytest
 with pytest.raises(ValueError): parse_json_value('{')
