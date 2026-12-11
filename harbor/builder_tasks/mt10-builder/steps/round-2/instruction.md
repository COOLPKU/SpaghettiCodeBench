# Round 2: Report duration

Add report_duration(report) returning the sum of top-level frame times.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert report_duration(make_frame('f','x',1,2.5)) == 2.5

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
