# Round 41: Weighted pairwise summary

Add `weighted_pairwise_report(distributions,weights)` returning ordered `(i,j,weight,report)` rows where weight is the product of the corresponding validated ensemble weights.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- r=weighted_pairwise_report([[1,0],[0,1]],[0.25,0.75])
- assert len(r)==1 and r[0][:3] == (0,1,0.1875)
- with pytest.raises(ValueError): weighted_pairwise_report([[1,0]],[1,0])

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
