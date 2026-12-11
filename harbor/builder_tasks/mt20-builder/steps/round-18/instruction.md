# Round 18: Resolve operation records from registry

Add registry.resolve_operation(operation): look up the qualified operation id from the record.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert r.resolve_operation(SimpleNamespace(operation_id='show',router_controller='pets')) is fn

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
