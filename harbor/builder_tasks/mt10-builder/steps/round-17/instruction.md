# Round 17: Text source location

Text lines include file and line location.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert 'app.py:4' in render_text(make_report([{'function':'f','file':'app.py','line':4,'time':1}]))

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
