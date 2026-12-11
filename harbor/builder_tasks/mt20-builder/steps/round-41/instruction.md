# Round 41: Sort registered route inspection

Add Controller.routes sorted by (path, method) for stable inspection without changing dispatch behavior.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert c.routes == (a,b)
- assert c.routes == (a,b)

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
