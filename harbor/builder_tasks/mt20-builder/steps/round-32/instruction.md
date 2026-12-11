# Round 32: Adapt plain results into responses

Add adapt_response(result): preserve Response values and wrap any other result in Response.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert adapt_response(r) is r and adapt_response('x') == Response('x')
- assert adapt_response(None) == Response(None)

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
