# Round 3: Report whether a field is required

Add a read-only `FieldInfo.required` property. It is true exactly when both `default` and `default_factory` are `dataclasses.MISSING`. The result is the same whether the fields came from a class or an instance.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A field with a literal default and one with a factory default both report `required is False`; a bare annotation reports `required is True`.

Errors and side effects:
Introspection remains read-only; factories are not called and field order is unchanged.
