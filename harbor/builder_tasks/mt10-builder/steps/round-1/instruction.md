# Round 1: One-frame report

make_frame(function, file, line, time) returns a report containing one frame.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert make_frame('main', 'app.py', 3, 1.25)['frames'][0]['function'] == 'main'

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
