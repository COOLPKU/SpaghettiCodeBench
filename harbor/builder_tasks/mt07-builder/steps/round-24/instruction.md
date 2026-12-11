# Round 24: Map records without aliasing

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add FluxTable.map_records(function) applying once in source order and rebuilding a table from returned mappings while preserving the declared schema.

Observable contract: ['Mapping each record to add rate produces a new aligned column or declared-schema value.']

Errors and side effects: Function exceptions propagate; source table remains unchanged; returned values are copied.
