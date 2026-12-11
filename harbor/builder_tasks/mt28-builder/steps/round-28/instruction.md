# Round 28: Classical relative entropy

Add `relative_entropy(p,q)` in bits, returning positive infinity when p has positive mass where q is zero; equal valid dimensions required.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert relative_entropy([0.5,0.5],[0.25,0.75]) > 0
- assert math.isinf(relative_entropy([1,0],[0,1]))
- assert relative_entropy([0.2,0.8],[0.2,0.8]) == 0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
