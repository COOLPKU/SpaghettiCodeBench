# Round 14: Project records by schema labels

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add FluxRecord.select(columns, default=None) returning an independent record with unique requested keys in request order and rebuilt row.

Observable contract: ["select(['_value','missing'], default='NA') returns values and row in that order."]

Errors and side effects: Duplicate requests collapse; source record remains unchanged.
