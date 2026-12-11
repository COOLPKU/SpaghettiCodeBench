# Round 41: CLI help description

The parser help identifies this as a supplied profile report renderer, not a live profiler.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert 'profile report' in build_parser().description.lower()

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
