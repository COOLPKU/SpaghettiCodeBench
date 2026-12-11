def test_registry_get():
 from mediaforge import SchemaRegistry
 r=SchemaRegistry(); r.register('A',{}); assert r.get('A') == {}
