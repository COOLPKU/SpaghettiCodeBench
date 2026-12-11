# Round 26: Validate exported sample weights

Add validate_speedscope(document): each sampled profile must have one finite nonnegative numeric weight per sample. Reject bool weights, invalid sample/weight counts or negative/nonfinite weights with ValueError; return the input document when valid.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- One sample and weight 2.0 is valid; a negative weight or two weights for one sample raises ValueError.

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
