# Round 4: Look up a module in supplied fixtures

Add module_from_fixtures(name, modules): return only an exact key match from caller-supplied fixture modules; missing names raise ModuleNotFoundError and no imports are attempted.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert module_from_fixtures('controllers.pets', {'controllers.pets': fixture}) is fixture

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
