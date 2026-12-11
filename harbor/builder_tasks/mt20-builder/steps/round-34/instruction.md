# Round 34: Allow a per-controller response adapter

Controller accepts adapter=adapt_response; dispatch_response calls it exactly once on the handler result. Raw dispatch remains unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert c.dispatch_response(Route('/','GET','m.f','m')) == ('ok',3) and seen == [3]

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
