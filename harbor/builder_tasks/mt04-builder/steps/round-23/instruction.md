# Round 23: Set all values of a field

`set_all` replaces every same-name value with the supplied sequence, inserted at the first former position.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- set_all("x-a", ["1", "2"]) makes get_all == ["1", "2"]
- an empty sequence removes the field

Errors and side effects:
Values are validated before the field list changes.
