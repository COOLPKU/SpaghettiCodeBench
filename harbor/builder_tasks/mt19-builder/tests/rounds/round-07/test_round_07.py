def test_registry_register():
 from mediaforge import SchemaRegistry
 r=SchemaRegistry(); assert r.register('User',{'type':'object'}) is r
