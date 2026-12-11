# Round 3: Convert Flux cell datatypes

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Convert declared boolean, long, double, string and RFC3339 timestamp cells to native values; booleans are case-insensitive and unsupported datatypes raise FluxCsvParserException naming the datatype.

Observable contract: ['TRUE becomes True, 12 becomes int 12, 1.5 becomes float 1.5, and a timestamp becomes timezone-aware datetime.']

Errors and side effects: Unsupported datatype is a parser exception; conversion does not mutate source text.
