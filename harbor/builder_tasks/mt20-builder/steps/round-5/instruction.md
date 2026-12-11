# Round 5: Resolve a module attribute

Add attribute_from_module(module, name): return an existing named attribute; missing attributes raise LookupError with the name.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert attribute_from_module(SimpleNamespace(show=3), 'show') == 3

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
