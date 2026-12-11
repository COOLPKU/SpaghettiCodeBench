# Round 24: List required property names in the schema

Extend the generated object schema with a `required` array containing the Python names of fields that have neither a literal default nor a default factory, in declaration order. Include an empty list when no field is required.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- For a row with required `item_id`, defaulted `note`, and factory `tags`, `schema['required'] == ['item_id']`.
- A model with no fields yields `required == []`.

Errors and side effects:
No other schema keys change; factories are not invoked to classify requiredness.
