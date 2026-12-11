# Round 30: Hooks inside dictionary values

Publish hook application inside converted mappings: a hook registered for int transforms the values of dict[str, int] and both sides of dict[int, int].

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- int hook adding 5 turns {"a": 1} into {"a": 6}
- int hook adding 5 turns {1: 1} into {6: 6}

Errors and side effects:
The hook runs once per converted part; mapping structure and key ordering are preserved.
