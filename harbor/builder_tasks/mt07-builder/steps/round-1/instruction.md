# Round 1: Parse one annotated CSV table

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add parse_flux_csv(text) returning a TableList for one minimal Flux-style annotated CSV stream with a header and one data row. The #datatype, #group, and #default annotation rows must each match the header width. For the three-column fixture, use #datatype,string,long,string; #group,false,false,false; #default,_result,,; and result,table,_value with one data row. The returned values are result='_result', table=integer 0, and _value='7' (string).

Errors and side effects: Malformed row width raises ValueError; input text and returned row containers are independent.
