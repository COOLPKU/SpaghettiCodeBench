# Round 29: Collect distinct values

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add TableList.distinct_values(column) returning first-seen distinct values using equality, including unhashable values and None/missing.

Observable contract: ['[3,None,3,0,2,missing] returns [3,None,0,2].']

Errors and side effects: Returned list is new; source records are unchanged; empty input returns [].
