# Round 8: Total time summary

Include total_time as the sum of frame times in summarize.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert summarize(make_report([{'time':.2},{'time':.3}]))['total_time'] == .5

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
