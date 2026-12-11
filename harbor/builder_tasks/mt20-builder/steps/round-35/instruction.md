# Round 35: Adapt explicit status tuples

adapt_response accepts a two-tuple (body, status) with an integer status; convert it to Response(body, status). Existing Response objects remain unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert adapt_response(('created',201)) == Response('created',201)
- assert adapt_response(['a',201]) == Response(['a',201])
- assert adapt_response(('a',True)) == Response(('a',True))

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
