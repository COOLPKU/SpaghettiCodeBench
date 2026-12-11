# Round 4: Nonempty function names

Reject frames whose function is empty or not a string.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(ValueError): validate_report({'frames':[{'function':'','file':'x','line':1,'time':1}]})

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
