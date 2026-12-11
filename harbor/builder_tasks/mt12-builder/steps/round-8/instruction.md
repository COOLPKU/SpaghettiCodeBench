# Round 8: Add a kebab-case rename style

Extend `wire` with `rename='kebab'`, mapping each underscore in a Python field name to a hyphen while leaving the rest of the name unchanged. Explicit `encode_name` metadata still wins. Any style outside `None`, `'camel'`, and `'kebab'` raises ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- On `item_id`, `rename='kebab'` produces `item-id`; `plain` stays `plain`.
- A field with explicit metadata keeps that alias under the kebab style.

Errors and side effects:
Unsupported styles raise ValueError before the class is modified; field order is unchanged.
