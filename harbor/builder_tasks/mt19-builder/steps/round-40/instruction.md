# Round 40: Isolate registered schemas

SchemaRegistry.register stores a deep copy and get returns a deep copy, preventing external schema mutations from changing later validation.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_schema_isolation():
 from mediaforge import SchemaRegistry
 schema={'type':'object','required':['id']}
 r=SchemaRegistry(); r.register('A',schema); schema['required'].clear()
 r.get('A')['required'].clear()
 assert r.validate('A',{}) == ['missing required field: id']


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert r.validate('A',{}) == ['missing required field: id']

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
