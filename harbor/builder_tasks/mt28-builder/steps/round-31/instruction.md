# Round 31: Compose stochastic channels

Add `compose_stochastic(after,before)` returning matrix product `after @ before`; each argument is a valid column-stochastic matrix and inner dimensions must match.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert compose_stochastic([[0,1],[1,0]],[[0,1],[1,0]]) == [[1,0],[0,1]]
- assert compose_stochastic([[0.2],[0.8]],[[1]]) == [[0.2],[0.8]]

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
