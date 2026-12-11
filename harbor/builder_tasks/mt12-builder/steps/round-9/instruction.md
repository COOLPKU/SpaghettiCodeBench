# Round 9: Look up a field by encoded name

Add `fieldwire.field_by_encode_name(type_or_instance, encode_name)` returning the `FieldInfo` whose `encode_name` equals the argument, accepting dataclass classes and instances. Compare encoded names only, so a Python name that differs from its alias does not match when passed in alias mode. Raise KeyError for an unknown name.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- For `account_id` aliased to `accountId`, lookup by `accountId` returns the field with Python name `account_id`; lookup by `account_id` raises KeyError.

Errors and side effects:
Unknown encoded names raise KeyError. No metadata is changed and no factory runs.
