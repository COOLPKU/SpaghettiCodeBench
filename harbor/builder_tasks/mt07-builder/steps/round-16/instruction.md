# Round 16: Select complete table schemas

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add FluxTable.select(columns) returning a new table with unique requested labels, copied metadata, None for absent values, and rebuilt rows. A requested label absent from the source creates a new column whose values are None; duplicate requested labels or duplicate source schema labels raise ValueError.

Observable contract: ["select(['v','host']) reorders columns and rows while retaining table ids."]

Errors and side effects: Unknown/repeated labels and duplicate source schema labels raise ValueError.
