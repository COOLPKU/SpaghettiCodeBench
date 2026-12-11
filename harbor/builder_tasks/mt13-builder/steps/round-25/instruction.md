# Round 25: Converted list parameters

Add type=None to list extraction, converting each item. An item whose conversion raises ValueError or TypeError is skipped for optional access and is a BadRequest for required access; other exceptions propagate.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- type=int on n=1&n=x&n=3 returns [1, 3]
- required=True with an invalid item raises BadRequest

Errors and side effects:
Conversion is attempted for every raw item; filtering does not hide required failures.
