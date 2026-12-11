def test_registry_pipeline_38():
 from mediaforge import SchemaRegistry, make_validated_response
 r=SchemaRegistry(); r.register("A",{"type":"object"})
 assert make_validated_response({},r,"A","application/json")[0] == 200
