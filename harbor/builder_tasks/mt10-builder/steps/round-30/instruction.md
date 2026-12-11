# Round 30: Report output file

write_report(path, report, format) writes rendered output and returns the destination path.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert p.read_text().startswith('Profile report')

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
