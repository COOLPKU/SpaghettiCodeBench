# Round 21: Diagonal-state trace distance

Add `diagonal_trace_distance(a,b)` as half the coordinate L1 distance.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert diagonal_trace_distance([1,0],[0.25,0.75]) == 0.75
- assert diagonal_trace_distance([0.5,0.5],[0.5,0.5]) == 0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
