# Round 32: Registry label lookup

`registry.find(label, value)` returns the tasks whose `labels[label]` equals `value` in registration order, or an empty list when nothing matches.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- find('team', 'ops') returns ['a', 'c'] in registration order
- an unknown label value returns an empty list

Errors and side effects:
- Lookup never mutates records or ordering.
