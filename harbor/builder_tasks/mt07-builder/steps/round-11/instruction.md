# Round 11: Copy points independently

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add Point.copy() preserving measurement, time, precision, fields, tags, and type overrides while shallow-copying each mutable mapping.

Observable contract: ['Editing clone field/tag changes only clone line protocol.']

Errors and side effects: Nested values may be shared; source point is not changed.
