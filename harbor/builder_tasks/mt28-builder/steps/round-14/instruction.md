# Round 14: Pure-state inner-product magnitude

Add `pure_overlap(a,b)` returning the absolute inner product magnitude of valid equal-length normalized amplitude vectors.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert pure_overlap([1,0], [0,1]) == 0
- assert math.isclose(pure_overlap([1,0], [1/math.sqrt(2),1/math.sqrt(2)]), 1/math.sqrt(2))

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
