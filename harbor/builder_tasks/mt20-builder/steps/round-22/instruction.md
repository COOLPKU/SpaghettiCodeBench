# Round 22: Bind route parameters explicitly

Add bind_parameters(route, path_values, query_values=None, body=None): select named route path values, then add query values unless already set, then body keys unless already set.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert bind_parameters(r, {'id':2,'extra':3}, {'q':4}) == {'id':2,'q':4}

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
