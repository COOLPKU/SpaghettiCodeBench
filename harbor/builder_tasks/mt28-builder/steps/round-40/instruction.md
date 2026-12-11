# Round 40: Pairwise distribution report

Add `pairwise_report(distributions)` returning an ordered list of `(i,j,report)` for each unordered pair i<j; reject an empty collection or inconsistent dimensions.

Preserve all earlier published behavior. Implement this in the product namespace `statekind`. Use only the Python standard library; do not import the original upstream product.

Examples:
- r=pairwise_report([[1,0],[0,1],[0.5,0.5]])
- assert [(i,j) for i,j,_ in r] == [(0,1),(0,2),(1,2)]
- assert pairwise_report([[1]]) == []

Errors and side effects:
Raise ValueError for invalid inputs described above; do not mutate input sequences.
