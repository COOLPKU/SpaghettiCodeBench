# Round 36: Register routes by exact path and method

Add Controller.add_route(route): reject duplicate (path, method) pairs and store the route. Expose routes as an insertion-ordered tuple snapshot.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert c.routes == (r,)

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
