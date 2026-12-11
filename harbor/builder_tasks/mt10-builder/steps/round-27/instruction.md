# Round 27: Format dispatch

render(report, format) selects text, json, or speedscope and rejects unknown formats. `render(report, 'text')` begins with the fixed line `Profile report`; `render(report, 'json')` returns JSON text; `render(report, 'speedscope')` returns the Speedscope JSON document.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(ValueError): render(make_report([]),'xml')

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
