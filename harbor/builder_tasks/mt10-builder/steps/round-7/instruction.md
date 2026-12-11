# Round 7: Frame count summary

summarize(report) returns a frame_count field.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert summarize(make_report([{'function':'a'}]))['frame_count'] == 1

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
