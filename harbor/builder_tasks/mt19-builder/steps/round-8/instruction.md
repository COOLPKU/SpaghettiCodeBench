# Round 8: Lookup registered schema

Add get(name) returning registered schema or KeyError.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_registry_get():
 from mediaforge import SchemaRegistry
 r=SchemaRegistry(); r.register('A',{}); assert r.get('A') == {}


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- r=SchemaRegistry(); r.register('A',{}); assert r.get('A') == {}

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
