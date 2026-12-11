# Round 16: Text report

render_text(report) emits one line per frame with function and time.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert 'main' in render_text(make_report([{'function':'main','time':1}]))

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
