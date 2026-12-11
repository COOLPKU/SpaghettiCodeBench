# Round 26: Bind positional-only controller parameters

Add bind_arguments(function, values): bind positional-only parameters from values into an ordered positional tuple and return the remaining keyword arguments; use Signature.bind to reject missing or unexpected names.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert bind_arguments(combine, {'a':2,'b':3}) == ((2,), {'b':3})

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
