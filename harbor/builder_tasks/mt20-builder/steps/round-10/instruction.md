# Round 10: Resolve against fixtures before standard library

Add resolve_operation(operation, modules=None): use fixture modules when provided, otherwise allowlisted standard modules; return a callable only.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert resolve_operation(SimpleNamespace(operation_id='math.sqrt'), {}) (16) == 4

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
