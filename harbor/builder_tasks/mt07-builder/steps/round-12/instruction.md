# Round 12: Export and restore point dictionaries

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add Point.to_dict() and Point.from_dict() round-trip with exactly measurement, tags, fields, time and field_types, using independent mappings.

Observable contract: ['Point.from_dict(point.to_dict(), precision) has identical line protocol and timestamp.']

Errors and side effects: Malformed dictionaries raise ValueError; editing exported mappings does not edit the point.
