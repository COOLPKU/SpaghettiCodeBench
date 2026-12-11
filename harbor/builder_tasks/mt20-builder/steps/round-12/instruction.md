# Round 12: Register one callable

Add registry.register(operation_id, function): store a callable under a nonempty id and reject non-callable values or duplicate ids.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert r.operation_ids == ('m.get',)

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
