# Round 7: Create schema registry

Add SchemaRegistry with register(name, schema), rejecting duplicate names and non-object schemas.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_registry_register():
 from mediaforge import SchemaRegistry
 r=SchemaRegistry(); assert r.register('User',{'type':'object'}) is r


Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- r=SchemaRegistry(); assert r.register('User',{'type':'object'}) is r

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
