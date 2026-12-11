# Round 38: Validate response against schema

Add make_validated_response(value, registry, schema_name, accept): return error_response with joined validation errors for invalid values, otherwise success_response.
Add make_validated_response(value, registry, schema_name, accept); reject invalid response then serialize.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_registry_pipeline_38():
 from mediaforge import SchemaRegistry, make_validated_response
 r=SchemaRegistry(); r.register("A",{"type":"object"})
 assert make_validated_response({},r,"A","application/json")[0] == 200


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert make_validated_response({},r,"A","application/json")[0] == 200

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
