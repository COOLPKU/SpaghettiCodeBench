# Round 3: Split module from attribute

Add split_operation_id(identifier): split on the final dot and return (module, attribute); reject names without both parts.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert split_operation_id('api.controllers.pets.show') == ('api.controllers.pets', 'show')

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
