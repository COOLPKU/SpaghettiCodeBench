# Round 28: Report file loading

load_report(path) reads UTF-8 JSON report data from a path.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert load_report(p)=={'frames':[]}

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
