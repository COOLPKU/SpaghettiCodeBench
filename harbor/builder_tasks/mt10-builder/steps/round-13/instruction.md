# Round 13: File suffix filtering

filter_file(report, suffix) keeps frames whose file ends with suffix.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert len(filter_file(make_report([{'file':'a.py'},{'file':'b.txt'}]),'.py')['frames']) == 1

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
