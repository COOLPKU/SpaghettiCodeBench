# Round 9: Serialize point line protocol

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add Point.to_line_protocol() with escaped measurement/tag/field text, deterministic tag and field order, and Influx-style bool/string/integer/float encoding.

Observable contract: ["Point('a b').tag('host','x,y').field('v',2) serializes as escaped measurement/tag and v=2i."]

Errors and side effects: A point with no fields returns an empty string; no state is mutated by serialization.
