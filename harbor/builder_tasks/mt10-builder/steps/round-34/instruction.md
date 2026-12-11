# Round 34: CLI output routing

main(argv) reads the report and writes rendered output to stdout when output is '-', which is the default when no output option is supplied.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert main([str(p)])==0

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
