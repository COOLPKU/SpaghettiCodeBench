# Round 23: Speedscope frame table

render_speedscope(report) emits a Speedscope-compatible file with shared frame names and no profile when there are no samples yet.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert v['shared']['frames'][0]['name']=='f' and v['profiles']==[]

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
