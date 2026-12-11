# Round 25: Validate registered schema

Add SchemaRegistry.validate(name, value): validate against the named registered schema, raising KeyError for unknown names and returning the same ordered error list as validate().
SchemaRegistry.validate(name, value) validates against registered schema.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_registry_pipeline_25():
 from mediaforge import SchemaRegistry, SchemaRegistry
 r=SchemaRegistry(); r.register("A",{"type":"object"})
 assert r.validate("A",{}) == []

The following additional probe is part of the same round behavior:
- import pytest; with pytest.raises(ValueError): r.register('A', {}); with pytest.raises(KeyError): r.get('missing')

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert r.validate("A",{}) == []

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
