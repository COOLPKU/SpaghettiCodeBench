# Round 30: Check request method against route

Add Controller.dispatch method argument; when supplied, uppercase and compare it to route.method, raising LookupError on mismatch before invocation.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert c.dispatch(Route('/','GET','m.f','m'), method='get') == 'called'

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
