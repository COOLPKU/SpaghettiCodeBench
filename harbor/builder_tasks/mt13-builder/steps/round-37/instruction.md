# Round 37: Parameter binding storage

Add bind_params(schema, *, partial=False, unknown="ignore") returning the get_params result and storing it on Request.params, replacing earlier bindings.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- request.bind_params({"a": {}}) == {"a": "1"}
- a second binding replaces request.params

Errors and side effects:
Request.params always equals the latest bound mapping; extraction errors publish nothing.
