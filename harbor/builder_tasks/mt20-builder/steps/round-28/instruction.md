# Round 28: Dispatch a registered operation

Add Controller.dispatch(route, **request): bind request.path/query/body mappings, invoke the registered operation, and return its raw result.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert c.dispatch(route, query={'a':2,'b':3}) == 5

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
