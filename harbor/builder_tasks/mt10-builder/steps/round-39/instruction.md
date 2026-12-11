# Round 39: CLI input error

Invalid JSON or an unreadable report path raises `ValueError` whose message begins with `cannot load report`.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(ValueError): load_report(p)

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
