# Round 23: Read ordinary CSV tables

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add TableList.from_csv(text, delimiter=',') parsing a headered ordinary CSV into one string-typed table, preserving quoted delimiters/newlines and skipping physically blank rows.

Observable contract: ['Exported CSV with a,b and quoted newline parses to the same strings and row order.']

Errors and side effects: Empty input returns empty TableList; duplicate headers or nonblank width mismatch raise ValueError; header-only yields empty table.
