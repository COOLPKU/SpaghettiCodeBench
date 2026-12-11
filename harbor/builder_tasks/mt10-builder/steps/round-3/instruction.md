# Round 3: Frame validation

validate_report rejects a frame missing function, file, line, or time with ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(ValueError): validate_report({'frames':[{'function':'f'}]})

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
