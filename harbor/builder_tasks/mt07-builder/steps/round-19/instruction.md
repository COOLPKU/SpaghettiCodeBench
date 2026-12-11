# Round 19: Group tables by keys

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add FluxTable.group_by(columns) returning TableList partitions in first-key appearance order, retaining record order and marking selected columns grouped.

Observable contract: ['Grouping host a,b,a creates tables [a rows 1,3] then [b row 2].']

Errors and side effects: Unknown/duplicate labels or unhashable keys raise ValueError; empty input yields no tables.
