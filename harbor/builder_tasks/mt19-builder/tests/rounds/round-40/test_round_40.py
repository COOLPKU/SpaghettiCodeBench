def test_schema_isolation():
 from mediaforge import SchemaRegistry
 schema={'type':'object','required':['id']}
 r=SchemaRegistry(); r.register('A',schema); schema['required'].clear()
 r.get('A')['required'].clear()
 assert r.validate('A',{}) == ['missing required field: id']
