# Round 27: Computational-basis probabilities

Add `measurement_probabilities(amplitudes)` returning the ordered computational-basis outcome probabilities of a valid pure state.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert measurement_probabilities([0,1]) == [0,1]
- assert math.isclose(sum(measurement_probabilities([1/math.sqrt(2),1j/math.sqrt(2)])),1)

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
