# Round 14: Support decorator registration

Add registry.operation(operation_id) decorator which registers and returns the original function.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert r.resolve('m.add')(2,3)==5
- assert r.resolve('m.add') is add

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
