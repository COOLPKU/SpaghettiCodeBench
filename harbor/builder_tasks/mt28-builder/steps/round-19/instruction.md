# Round 19: Diagonal-state overlap

Add `diagonal_overlap(a,b)` returning Tr(rho sigma)=sum_i a_i*b_i for valid equal-size diagonals.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert diagonal_overlap([0.5,0.5],[0.5,0.5]) == 0.5
- assert diagonal_overlap([1,0],[0,1]) == 0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
