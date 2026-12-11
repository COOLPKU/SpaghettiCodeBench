# Round 25: Difference adjacent values

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add FluxTable.difference(column, non_negative=False) returning rows after the first with current-minus-previous, null propagation, and optional negative-to-None behavior.

Observable contract: ['[2,5,1] becomes [3,-4], and non_negative makes -4 None.']

Errors and side effects: Unknown column raises ValueError; missing/None operands yield None; source unchanged.
