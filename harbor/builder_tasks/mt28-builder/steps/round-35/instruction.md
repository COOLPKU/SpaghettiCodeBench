# Round 35: Stochastic channel powers

Add `stochastic_power(channel,exponent)` for square channels and nonnegative integer (not bool) exponents; exponent zero returns identity.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert stochastic_power([[0,1],[1,0]],0) == [[1.0,0.0],[0.0,1.0]]
- assert stochastic_power([[0,1],[1,0]],2) == [[1,0],[0,1]]
- with pytest.raises(ValueError): stochastic_power([[1]],[True])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
