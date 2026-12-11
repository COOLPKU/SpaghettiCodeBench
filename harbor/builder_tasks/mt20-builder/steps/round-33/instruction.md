# Round 33: Expose adapted controller responses

Add Controller.dispatch_response(route, **request): invoke dispatch and adapt its raw result. Keep dispatch returning raw values.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert Controller(r).dispatch_response(Route('/','GET','m.f','m')) == Response('ok')

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
