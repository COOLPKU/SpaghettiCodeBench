# Round 15: Build tables from records

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add FluxTable.from_records(records, columns=None, table_id=0), inferring first-appearance labels or copying a supplied unique schema and filling missing cells with None.

Observable contract: ['Rows {a:1},{b:2,a:3} infer columns a,b and rows [1,None],[3,2].']

Errors and side effects: Duplicate supplied labels raise ValueError; undeclared keys are discarded and inputs are not aliased.
