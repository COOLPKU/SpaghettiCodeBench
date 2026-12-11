# Round 33: Bound discovery depth

discover_config(depth=1) inspects only the starting directory; depth=2 also inspects its parent.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- depth 1 misses, depth 2 finds 94

Errors and side effects:
- No error; None means no configuration found.
