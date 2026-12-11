# Round 19: Build routes from explicit records

Add Route as an immutable record with path, method, operation_id, controller_module, and path_parameters fields. `path_parameters` defaults to an empty tuple when omitted; earlier calls may still pass it explicitly.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert r.path == '/pets/{id}' and r.method == 'GET'

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
