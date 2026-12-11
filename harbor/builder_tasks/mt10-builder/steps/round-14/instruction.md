# Round 14: Minimum time filtering

filter_min_time(report, threshold) keeps frames at or above threshold.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert [f['time'] for f in filter_min_time(make_report([{'time':.1},{'time':.5}]),.5)['frames']] == [.5]

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
