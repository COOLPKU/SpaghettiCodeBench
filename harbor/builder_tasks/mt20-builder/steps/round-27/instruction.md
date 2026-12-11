# Round 27: Validate required arguments before invocation

Add validate_binding(function, values): use inspect.signature.bind to report missing or unexpected argument errors before handler execution.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate_binding(f, {'a':1}) == {'a':1}

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
