# Round 9: Resolve an explicitly named standard module

Add resolve_standard_module(name): import only an exact allowlisted standard-library module from math, statistics, or operator; other names raise ModuleNotFoundError.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert resolve_standard_module('math').sqrt(9) == 3

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
