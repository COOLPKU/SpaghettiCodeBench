# Round 20: Normalize route method names

Add Route construction normalization: method is uppercased and path_parameters is stored as a tuple.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert r.method == 'GET' and r.path_parameters == ('id',)

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
