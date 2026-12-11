# Round 15: Stable time ordering

order_frames(report) returns a new report ordered by descending time, preserving ties.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert [f['function'] for f in order_frames(make_report([{'function':'a','time':1},{'function':'b','time':2}]))['frames']] == ['b','a']

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
