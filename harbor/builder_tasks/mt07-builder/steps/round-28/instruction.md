# Round 28: Find first matching record

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add TableList.find_record(predicate, default=None) returning the first truthy match in flattened order, stopping immediately or returning default.

Observable contract: ['Predicate sees [1,2] and returns record 2 without evaluating later records.']

Errors and side effects: Predicate exceptions propagate; no source mutation.
