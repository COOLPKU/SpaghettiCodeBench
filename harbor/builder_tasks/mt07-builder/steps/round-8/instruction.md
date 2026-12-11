# Round 8: Validate point dimensions

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Reject missing or empty measurement, field keys, and tag keys with ValueError while preserving valid replacement semantics.

Observable contract: ["Point('m').field('v',1).field('v',2) has one replacement; None or '' measurement/field/tag key raises ValueError."]

Errors and side effects: Invalid insertion leaves prior point state unchanged.
