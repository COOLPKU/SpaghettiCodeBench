# Round 1: Resolve explicit operation ids

Add resolve_operation_id(operation): return a nonempty string operation_id unchanged; reject absent, empty, or non-string identifiers with ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert resolve_operation_id(SimpleNamespace(operation_id='math.sqrt')) == 'math.sqrt'

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
