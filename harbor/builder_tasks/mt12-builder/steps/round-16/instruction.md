# Round 16: Convert encoded and nested mapping input

Extend `from_mapping` with an `encoded=False` keyword. When true, keys are interpreted as encoded aliases. When a field is annotated directly with a dataclass class and its value is a mapping, convert that value recursively with the same `encoded` setting. If one mapping supplies both a Python name and a differing alias for the same field, raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `from_mapping(Parent, {'childValue': {'value': 6}}, encoded=True)` produces `Parent(Child(6))`.
- A mapping containing both `child_value` and `childValue` raises ValueError.

Errors and side effects:
Alias collisions raise ValueError before construction. Non-mapping values for nested models pass through unchanged. Missing required fields still raise ValueError.
