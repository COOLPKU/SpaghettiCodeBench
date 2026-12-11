# Round 24: Speedscope sampled profile

Speedscope export contains one sampled profile with frame indices and weights.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert p['samples']==[[0]] and p['weights']==[2]

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
