# Round 6: Expose safe record access

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add FluxRecord mapping access, table identifier, values, and row properties; missing mapping keys raise KeyError and indexed schema access returns None for absent values.

Observable contract: ["record['_value'] returns its value; record.table is stable; record.row follows schema; record['missing'] raises KeyError."]

Errors and side effects: Returned values/rows are shallow independent copies when copied; source table is not changed by access.
