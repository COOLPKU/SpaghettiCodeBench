# Round 19: JSON report

render_json(report) serializes report data as JSON.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert json.loads(render_json(make_report([{'function':'x'}])))['frames'][0]['function']=='x'

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
