# Round 8: Resolve a batch in order

Add resolve_many(operations, modules), returning fixture callables in input order and propagating the first lookup error.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert resolve_many([SimpleNamespace(operation_id='m.a'), SimpleNamespace(operation_id='m.b')], {'m': SimpleNamespace(a=a,b=b)}) == [a,b]
- assert resolve_many(iter(()), {}) == []

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
