# Round 20: Reduce nullable columns

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add FluxTable.aggregate(column, operation) for count/sum/min/max/mean, ignoring None/missing values and returning defined empty results.

Observable contract: ['[2,None,4] gives count 2, sum 6, mean 3, min 2, max 4.']

Errors and side effects: Unknown column/operation raises ValueError; incompatible native values raise TypeError; no mutation.
