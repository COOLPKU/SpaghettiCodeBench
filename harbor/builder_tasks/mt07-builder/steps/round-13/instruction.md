# Round 13: Merge narrow Flux records

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add Point.from_flux_records(records) requiring one measurement/time/tag series, merging distinct fields and rejecting conflicting values or empty input.

Observable contract: ['user and idle records merge into one line with both fields.']

Errors and side effects: Series/time mismatch or conflicting field raises ValueError; input records are unchanged.
