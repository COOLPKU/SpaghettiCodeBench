# Round 40: Frame-count summary output

CLI --summary writes the deterministic function summary instead of frame rendering. Each line is exactly `function_name: time` in the same descending-time/name order as function_summary, and stdout is used when the output option is `-`.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert build_parser().parse_args(['x','--summary']).summary is True

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
