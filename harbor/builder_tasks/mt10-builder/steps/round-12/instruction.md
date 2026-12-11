# Round 12: Function name filtering

filter_function(report, name) keeps frames with an exact function name.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert [f['function'] for f in filter_function(make_report([{'function':'a'},{'function':'b'}]),'b')['frames']] == ['b']

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
