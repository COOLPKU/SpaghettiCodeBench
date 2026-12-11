# Round 36: Channel output distribution

Add `channel_output(channel,p)` as a named operation applying a validated stochastic channel to a validated input distribution.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert channel_output([[0,1],[1,0]],[1,0]) == [0,1]
- with pytest.raises(ValueError): channel_output([[1,0]],[1,0])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
