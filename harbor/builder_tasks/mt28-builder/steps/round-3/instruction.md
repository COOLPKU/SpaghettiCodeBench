# Round 3: Classical overlap

Add `distribution_overlap(p, q)` returning the dot product of equally sized valid probability vectors.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert distribution_overlap([1,0], [0.25,0.75]) == 0.25
- with pytest.raises(ValueError): distribution_overlap([1], [0.5,0.5])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
