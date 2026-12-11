# Round 21: Convert query tables to points

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add TableList.to_points() producing one new Point per flattened record via Point.from_flux_record, preserving order and typed values.

Observable contract: ['Two tables produce two independent points whose lines follow flattened record order.']

Errors and side effects: Invalid source records propagate ValueError; empty input returns []; source records are unchanged.
