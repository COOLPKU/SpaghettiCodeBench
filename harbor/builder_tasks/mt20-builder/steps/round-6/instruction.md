# Round 6: Resolve through controlled fixtures

Add resolve_from_fixtures(operation, modules): combine qualification, splitting, exact fixture module lookup, and attribute lookup.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert resolve_from_fixtures(record, {'pets': SimpleNamespace(show=fn)}) is fn

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
