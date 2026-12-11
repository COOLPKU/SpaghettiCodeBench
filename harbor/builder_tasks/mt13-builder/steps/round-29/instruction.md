# Round 29: Native JSON parameter source

Add source="json": use the parsed JSON object. Scalar JSON values act as one item, arrays as repeated items, and native JSON types are returned without string coercion. A non-object JSON body raises BadRequest. type, normalize and choices still apply when provided.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a JSON number is returned as int
- a JSON array feeds get_param_list

Errors and side effects:
The JSON document must be an object; malformed or missing JSON raises BadRequest rather than acting as an empty source.
