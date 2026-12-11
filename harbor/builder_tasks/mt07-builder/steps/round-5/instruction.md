# Round 5: Collect multiple Flux tables

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Return a TableList preserving table identifiers and source order when one annotated CSV stream contains multiple result/table groups, including empty groups.

Observable contract: ['Two groups produce two tables; each record.table is its declared numeric table id; an empty group retains its schema.']

Errors and side effects: Inconsistent row widths fail the parse; no records move between tables.
