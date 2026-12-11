# Round 37: CLI top limit

Add --top nonnegative integer to restrict summary/render output to the highest-time functions.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert build_parser().parse_args(['x','--top','2']).top==2

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
