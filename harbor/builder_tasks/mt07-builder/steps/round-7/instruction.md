# Round 7: Bridge records to points

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add Point.from_flux_record(record) using _measurement, _field, _value and optional _time; copy remaining non-system columns as tags and return an editable Point.

Observable contract: ["A record with host='a' becomes measurement m, field v, tag host=a, and its timestamp."]

Errors and side effects: Missing/empty measurement or field raises ValueError; underscore-prefixed, result, and table metadata are not tags.
