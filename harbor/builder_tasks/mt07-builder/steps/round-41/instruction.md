# Round 41: Close a loopback batching writer

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Exercise WriteApi.close() with the real HTTP transport: close drains one pending batch, marks the writer closed after success, and repeated close is idempotent.

Observable contract: ['close() posts one pending point; a second close posts nothing and a later write raises RuntimeError.']

Errors and side effects: A failed close leaves the pending batch available and does not claim delivery.
