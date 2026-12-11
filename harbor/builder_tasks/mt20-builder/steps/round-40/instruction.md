# Round 40: Resolve module-relative operation records

Add resolve_relative(operation_id, module_prefix, modules): qualify_relative then resolve_callable using only the supplied fixture modules; never import ambient modules.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert resolve_relative('.pets.show','api',{'api.pets':SimpleNamespace(show=fn)})() == 8

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
