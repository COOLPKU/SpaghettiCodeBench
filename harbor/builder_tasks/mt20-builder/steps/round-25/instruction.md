# Round 25: Choose explicit source precedence

Add parameter source precedence: body values override query values, while declared path values override both.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert bind_parameters(r, {'id':'path'}, {'id':'query','x':1}, {'id':'body','x':'body'}) == {'id':'path','x':'body'}
- assert bind_parameters(r, {'id':'path'}, {'x':1}, {'x':2})['x'] == 2

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
