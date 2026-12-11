# Round 34: Accumulate records to a batch threshold

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

When batch_size is greater than one, queue normalized records in input order and send exactly one newline-delimited batch when the threshold is reached; synchronous batch_size=1 remains immediate.

Observable contract: ['With batch_size=2, the first write sends nothing and the second sends both lines in order.']

Errors and side effects: The queue is cleared only after a successful send; source inputs are not mutated.
