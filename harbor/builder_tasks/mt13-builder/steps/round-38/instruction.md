# Round 38: Namespaced binding composition

Extend bind_params with namespace=None: None keeps replacement behavior; a nonempty string atomically adds the result under that namespace while preserving other bindings. Empty or non-string namespaces and existing namespace collisions raise ValueError without publishing the new result.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- request.bind_params({"a": {}}, namespace="first") stores {"a": "1"} at request.params["first"]
- a second namespace preserves the first binding

Errors and side effects:
The new mapping is built in a copy and assigned only on success.
