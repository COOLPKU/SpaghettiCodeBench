# Round 21: Indented JSON

render_json accepts indent and formats output accordingly.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert '\n' in render_json(make_report([]), indent=2)

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
