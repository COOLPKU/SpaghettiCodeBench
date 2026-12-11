# Round 33: CLI format option

The CLI parser accepts --format text, json, or speedscope.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert build_parser().parse_args(['x','--format','json']).format=='json'

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
