# Round 38: Channel output comparison

Add `output_pair_metrics(channel_a,channel_b,p)` returning keys `overlap`, `fidelity`, `total_variation`, and `euclidean` comparing outputs on the same input; require compatible channels.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- report=output_pair_metrics([[1,0],[0,1]],[[0,1],[1,0]],[1,0])
- assert report == {"overlap":0.0,"fidelity":0.0,"total_variation":1.0,"euclidean":math.sqrt(2)}

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
