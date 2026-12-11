# Round 18: Concatenate heterogeneous tables

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add TableList.concat_tables() unioning columns in first declaration order, resetting group flags false, filling missing values None, and flattening records independently.

Observable contract: ['Tables [host,x] and [y] yield host,x,y and two aligned rows.']

Errors and side effects: Duplicate labels within a source table raise ValueError; empty list yields empty table.
