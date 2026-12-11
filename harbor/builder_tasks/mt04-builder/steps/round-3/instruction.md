# Round 3: Join duplicate values for lookup

`get` joins every repeated physical value with a comma in wire order instead of returning the first one.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two X-A lines give get("X-A") == "one,two"
- single values are unchanged

Errors and side effects:
No spaces are inserted and an absent name still returns the default.
