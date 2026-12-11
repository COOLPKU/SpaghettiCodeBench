# Round 27: Stream flattened records

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add TableList.iter_records() as a lazy iterator yielding original records in table then record order, skipping empty tables and deferring traversal until iteration.

Observable contract: ['next(iter_records()) is the original first record; appending a table before advancing is observed.']

Errors and side effects: Edits through yielded records affect their source; no iteration starts at method call.
