def test_registry_pipeline_25():
 from mediaforge import SchemaRegistry
 r=SchemaRegistry(); r.register("A",{"type":"object"})
 assert r.validate("A",{}) == []
 import pytest
 with pytest.raises(ValueError): r.register('A', {})
 with pytest.raises(KeyError): r.get('missing')
