# Round 2: Classify comments and tables

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Make the Flux parser ignore blank/comment lines, classify #datatype/#group/#default annotations, and start a new table at each result/table boundary without treating a complete error row as data.

Observable contract: ['Two result/table groups become two FluxTables; blank lines do not add records; an error row raises FluxQueryException with its message.']

Errors and side effects: Malformed error payloads raise FluxCsvParserException; no partial table is returned on the failing call.
