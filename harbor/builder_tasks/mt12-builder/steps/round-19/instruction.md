# Round 19: Flatten leaf paths through directly nested models

Add `fieldwire.field_paths(cls)` returning dotted Python-name paths for leaves in declaration order. Recurse only through fields annotated directly with a dataclass class; list, dict, union, container, string, and cyclic annotations are leaves. Raise TypeError for non-model input. Do not instantiate models.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- For `Geo(lat, lon)` and `Place(address: Geo, nearby: list, note: str)`, the result is `('address.lat', 'address.lon', 'nearby', 'note')`.
- Order follows declaration even when nested fields sit between scalar fields.

Errors and side effects:
Container and union annotations are leaves. No model is constructed. Non-models raise TypeError.
