# Round 20: Required parameter errors

Add required=False: a missing required scalar raises BadRequest; a present empty string still counts as present. Optional absence returns default.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- get_param("a", required=True) == "" for a=
- get_param("missing", required=True) raises BadRequest

Errors and side effects:
The error is BadRequest, not KeyError; defaults are ignored when required input is absent.
