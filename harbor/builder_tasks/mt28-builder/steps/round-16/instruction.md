# Round 16: Pure-state trace distance

Add `pure_trace_distance(a,b)` returning sqrt(max(0,1-|<a,b>|^2)) for valid equal-size normalized pure states.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert pure_trace_distance([1,0], [0,1]) == 1
- assert pure_trace_distance([1,0], [1,0]) == 0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
