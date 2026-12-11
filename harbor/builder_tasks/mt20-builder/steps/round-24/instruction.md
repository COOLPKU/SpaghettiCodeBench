# Round 24: Allow omitted path mappings

bind_parameters allows path_values to be omitted or None, treating it as an empty mapping. Declared required path names still raise KeyError when absent.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert bind_parameters(r) == {}
- assert bind_parameters(r, {'secret':1}) == {}

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
