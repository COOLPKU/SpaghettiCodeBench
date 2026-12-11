# Round 22: JSON sort control

render_json accepts sort_keys and honors false to retain insertion order.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert render_json({'z':1,'a':2},sort_keys=False).startswith('{\"z\"')

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
