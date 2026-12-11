# Round 30: Disallow additional root properties

Extend `json_schema` with `additional_properties=True`. When the argument is false, add `'additionalProperties': False` to the root object schema only. The default keeps the previous output without that keyword, and nested `$defs` schemas are unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `json_schema(Row, additional_properties=False)['additionalProperties'] is False`.
- The default call still returns a scalar property schema as before.

Errors and side effects:
The flag affects the root schema only; no model is instantiated.
