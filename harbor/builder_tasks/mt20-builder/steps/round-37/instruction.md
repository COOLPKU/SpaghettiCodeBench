# Round 37: Dispatch by exact path and method

Add Controller.dispatch_request(path, method, **request): select only an exact path/method route, invoke dispatch, then convert its raw return value through dispatch_response so the public result is a Response. A handler returning `'ok'` therefore yields `Response('ok')`.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert c.dispatch_request('/x','get') == Response('ok')

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
