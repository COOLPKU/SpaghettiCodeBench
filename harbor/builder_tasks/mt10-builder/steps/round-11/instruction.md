# Round 11: Top function limit

function_summary accepts limit=None or a nonnegative integer and returns only that many rows.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert function_summary(make_report([{'function':'a','time':2},{'function':'b','time':1}]), limit=1) == [('a',2)]

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
