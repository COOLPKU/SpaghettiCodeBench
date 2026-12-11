# Round 4: Expose physical field values

`get_all` returns each physical value for a name separately, in wire order.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two X-A lines give get_all("x-a") == ["one", "two"]
- an absent name gives []

Errors and side effects:
Values are neither de-duplicated nor comma-split.
