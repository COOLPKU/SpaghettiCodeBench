# Round 7: Require the resolved object be callable

Add resolve_callable(operation, modules): resolve by fixtures and raise TypeError if the selected value is not callable.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert resolve_callable(SimpleNamespace(operation_id='m.f'), {'m': SimpleNamespace(f=fn)}) is fn

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
