# Round 17: Filter table records

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add FluxTable.filter_records(predicate) evaluating once per record in source order and returning an independent table with matching rows and unchanged schema.

Observable contract: ['Filtering v>=2 keeps matching records in original order and preserves empty schema.']

Errors and side effects: Predicate exceptions propagate; source records and columns are not changed.
