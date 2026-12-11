# Round 23: Reject duplicate path argument declarations

Route parameter declarations must be unique; reject duplicate names before dispatch.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:


Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
