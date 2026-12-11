# Round 26: Dephase a pure state

Add `dephase_amplitudes(amplitudes)` returning coordinate probabilities |amplitude_i| squared for a valid normalized pure state.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert dephase_amplitudes([1/math.sqrt(2),1j/math.sqrt(2)]) == [0.4999999999999999,0.4999999999999999]
- assert dephase_amplitudes([1,0]) == [1,0]

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
