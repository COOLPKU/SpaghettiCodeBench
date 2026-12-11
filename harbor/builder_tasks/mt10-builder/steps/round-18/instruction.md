# Round 18: Text total

Include total frame time in the text header.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert 'Total: 2' in render_text(make_report([{'function':'f','file':'x','line':1,'time':2}]))

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
