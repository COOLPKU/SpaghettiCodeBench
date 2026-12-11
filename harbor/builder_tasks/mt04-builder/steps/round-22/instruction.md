# Round 22: Clear a header collection

`Headers.clear` removes every physical field in place.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- clearing a two-field collection leaves it empty

Errors and side effects:
Lookup after clearing returns the default.
