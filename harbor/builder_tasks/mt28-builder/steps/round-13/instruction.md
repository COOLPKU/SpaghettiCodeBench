# Round 13: Validate pure-state amplitudes

Add `validate_amplitudes(values)` returning fresh complex amplitudes for a nonempty finite sequence with squared magnitudes summing to one within 1e-12. Reject invalid/non-normalized vectors with ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert validate_amplitudes([1,0]) == [1+0j, 0j]
- assert validate_amplitudes([1/math.sqrt(2), 1j/math.sqrt(2)])
- with pytest.raises(ValueError): validate_amplitudes([2])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
