# Round 6: Derive encoded names from field metadata

Give `FieldInfo` an `encode_name` attribute. `fields` derives it from `dataclasses.field(metadata={'encode_name': value})` when that metadata key is present; the value must be a nonempty string, otherwise ValueError is raised. Without the metadata key the encoded name equals the Python field name.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- For `account_id` declared with `metadata={'encode_name': 'accountId'}` and a plain `status`, `fields` reports encode names `accountId` and `status`.

Errors and side effects:
ValueError is raised for a non-string or empty `encode_name` metadata value. Python names and declaration order are unchanged.
