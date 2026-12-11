# Round 7: Remove a field

`remove` deletes every physical value for a name and returns the number of removed lines.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two X-A lines give remove("x-a") == 2
- removing an absent name returns 0

Errors and side effects:
Removal of an absent field changes nothing.
