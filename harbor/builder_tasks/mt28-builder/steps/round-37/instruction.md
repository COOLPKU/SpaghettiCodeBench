# Round 37: Channel output entropy

Add `output_entropy(channel,p)` returning Shannon entropy in bits of the channel output.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert output_entropy([[0.5],[0.5]],[1]) == 1
- assert output_entropy([[1,0],[0,1]],[1,0]) == 0

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
