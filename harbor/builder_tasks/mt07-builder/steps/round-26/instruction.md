# Round 26: Fill nullable values

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add FluxTable.fill(column, value=None, use_previous=False) with constant or carry-forward modes, preserving leading nulls and rejecting conflicting options.

Observable contract: ['[None,0,None,2,None] fills to [9,0,9,2,9] or previous mode [None,0,0,2,2].']

Errors and side effects: Unknown column or value+use_previous raises ValueError; source remains unchanged.
