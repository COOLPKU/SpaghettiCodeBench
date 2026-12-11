# Round 10: Sorted function summary

function_summary(report) returns (function, time) pairs descending by time, then name.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert function_summary(make_report([{'function':'b','time':1},{'function':'a','time':2}])) == [('a',2),('b',1)]

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
