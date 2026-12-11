# Round 39: Qualify operations with a module prefix

Add qualify_relative(operation_id, module_prefix): bare ids are prefixed, ids starting with a dot have that dot removed and are prefixed even if otherwise dotted; absolute dotted ids remain unchanged. Prefix must be a nonempty string.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert qualify_relative('show','api.pets') == 'api.pets.show'
- assert qualify_relative('.pets.show','api') == 'api.pets.show'
- assert qualify_relative('other.show','api') == 'other.show'

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
