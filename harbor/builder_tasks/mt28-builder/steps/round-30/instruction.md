# Round 30: Apply a stochastic channel

Add `apply_stochastic(channel,p)` returning q_i=sum_j channel[i][j]*p_j; channel columns are output distributions, and dimensions must match.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert apply_stochastic([[0,1],[1,0]],[0.8,0.2]) == [0.2,0.8]
- assert apply_stochastic([[0.2],[0.8]],[1]) == [0.2,0.8]

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
