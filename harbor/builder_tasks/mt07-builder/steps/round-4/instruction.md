# Round 4: Preserve schema metadata

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Represent each table column with index, label, datatype, group flag and default; align every record row to that schema and use defaults only for empty cells. At this round the `default` schema value and a default-filled row cell retain their stored text spelling; conversion of typed default text is not part of this round.

Observable contract: ['FluxColumn indexes are consecutive; group flags follow #group; #default fills an empty cell and row equals values in schema order.']

Errors and side effects: Conflicting metadata lengths raise ValueError; source mappings are not aliased.
