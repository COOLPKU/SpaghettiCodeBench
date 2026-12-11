# Round 17: Remove a registered operation

Add registry.unregister(operation_id): remove one operation and return its callable; unknown ids raise LookupError.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert r.unregister('m.f') is fn

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
