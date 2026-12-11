# Round 37: Generate deterministic schema examples

Add example_from_schema(schema): explicit example wins (including None); otherwise first enum value; otherwise object properties recursively, string="", integer=0, number=0.0, boolean=False, array=[], null=None. Return independent mutable values.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_examples():
 from mediaforge import example_from_schema
 schema={'type':'object','properties':{'id':{'type':'integer'},'name':{'example':'Ada'}}}
 assert example_from_schema(schema) == {'id':0,'name':'Ada'}
 assert example_from_schema({'type':'string','example':None}) is None

The following additional probe is part of the same round behavior:
- assert example_from_schema({'type':'string','enum':['a','b']}) == 'a'; assert example_from_schema({'type':'object','properties':{'n':{'type':'integer'},'ok':{'type':'boolean'}}}) == {'n':0,'ok':False}

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert example_from_schema(schema) == {'id':0,'name':'Ada'}
- assert example_from_schema({'type':'string','example':None}) is None

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
