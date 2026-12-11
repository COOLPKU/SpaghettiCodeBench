# Round 29: Resolve dispatch through controller module

Controller.dispatch resolves operation_id bare names relative to route.controller_module, while dotted ids remain absolute.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert Controller(r).dispatch(Route('/','GET','show','pets')) == 'ok'

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
