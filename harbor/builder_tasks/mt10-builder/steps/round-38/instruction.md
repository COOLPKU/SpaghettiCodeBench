# Round 38: Exclusive output file creation

Extend write_report(path, report, format='text', *, exclusive=False). When exclusive=True create a UTF-8 output file only if it does not already exist; an existing target raises FileExistsError without changing bytes. Default replacement and parent-directory creation remain unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- exclusive=True writes a new file; a second call raises FileExistsError and preserves its bytes.

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
