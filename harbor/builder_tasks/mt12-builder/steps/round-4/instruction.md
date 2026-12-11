# Round 4: Report whether a field has a configured default

Add a read-only `FieldInfo.has_default` property defined as the negation of `required`. It is true for both literal defaults and default factories and false for bare fields.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A bare field reports `has_default is False`; literal and factory fields report `has_default is True`.

Errors and side effects:
The property is read-only and consistent for class and instance introspection; factories are not invoked.
