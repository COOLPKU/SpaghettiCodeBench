# Round 6: Multiple frame reports

make_report(frames) stores the supplied frames in order.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert [f['function'] for f in make_report([{'function':'a'},{'function':'b'}])['frames']] == ['a','b']

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
